#!/usr/bin/env python3
"""
MW_248 — Hyperboloid Paradox Moiré Counter-Helix Pen & Brush Studio Cup
(Zero-Swap Bayonet Edition)
=======================================================================
Procedural CAD Generator + Mechanical Clearance & Printability QA Suite
for `@CosplayDad3D` Viral MakerWorld Collection (Wave B).

Parts (4 separate watertight 2-manifold STLs, 0 supports, 0 AMS swaps):
  1. MW248_01_Outer_CounterHelix_Lattice_Shell.stl  (prints upright on Z=0)
  2. MW248_02_Inner_Moire_Core_DripBase.stl         (prints upright on Z=0, debossed 22mm shield)
  3. MW248_03_TwistLock_4Quad_Brush_Divider.stl     (prints INVERTED on Z=0)
  4. MW248_04_Sunburst_Drip_Drain_Coaster.stl       (prints upright on Z=0)

All 4 parts pack cleanly onto ONE 256x256 mm Bambu plate (and every part +
2-color split fits A1 Mini 180x180 mm) with ZERO supports and ZERO glue.
"""

from __future__ import annotations

import datetime
import json
import math
from pathlib import Path
import shutil
import sys
import time
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
for _p in (SUITE_DIR, SCRIPTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
from cosplaydad_maker_mark import write_vgroove_cutter_stl

# ===========================================================================
# Metadata & Stage 1 Blueprint Record
# ===========================================================================
CODE = "MW_248"
SLUG = "MW_248_Optical_Ambiguous_Twist_Pen_And_Brush_Cup"
CATEGORY = "Architectural Desk Aesthetic & Optical Moire Art"
ALLOW_PIP = False
MAKERS_SUPPLY_BOM: list[str] = []

CHOSEN_RIFF_TITLE = (
    "Hyperboloid Paradox Moiré Counter-Helix Pen & Brush Studio Cup "
    "(Zero-Swap Bayonet Edition)"
)
RIFF_IMPROVEMENT_SUMMARY = (
    "Transforms generic static fluted cups and stringy Voronoi meshes into a 100% "
    "support-free, zero-AMS-swap, 4-part architectural optical desk & cosplay-painting "
    "instrument (Ø94.00 mm OD x 118.20 mm assembled height; all 4 parts pack on ONE "
    "256x256 mm plate and every individual part + 2-color plate fits A1 Mini 180x180 mm): "
    "(1) True Optical-Ambiguity + Walking-Parallax Kinetic Moire: a 16 CW (+78.75 deg) + "
    "16 CCW (-78.75 deg) diamond-cross-section counter-helical hyperboloid outer lattice "
    "(<=35.5 deg helix angle, 0.00% steep overhangs -> 0% stringing) spaced 2.80-6.00 mm "
    "radially in front of a deep 1.60 mm 32-vertical-flute harmonic contrast core liner "
    "generates a living Escher-like shimmering optical interference wave as you walk past "
    "without any electronics or multi-layer filament swaps; "
    "(2) Full-Trajectory-Verified Dual 45-deg-Ramped Zero-Overhang Bayonet Locks + Stepped "
    "Coaxial Journal: a stepped coaxial cascade (Ø77.60 mm core journal < Ø78.80 mm shell "
    "bayonet lugs < Ø79.20 mm hyperboloid waist) lets the outer lattice cage drop straight "
    "down unobstructed over the core and twist-lock 30 deg CW onto a 3-lug cam-bayonet base "
    "with positive axial pullout retention while the outer shell's 45-deg-flared upper collar "
    "seals the optical air-gap coaxially against dropped pens and top wobble; "
    "(3) Cosplay Artist Ergonomics: 4 deep sculpted 2.90 mm wet-brush rest saddles integrated "
    "on the outer shell's top collar hold wet brushes horizontally without rolling, an "
    "inverted-printing twist-in 4-quadrant gothic-arch divider with a central Ø18.40 mm "
    "detail-brush halo locks behind a beefy 1.88 mm core rim lip so tight markers never pull "
    "the grid out, and a removable solid-bottom 14-rib sunburst drip-drain coaster with two "
    "wide sliver-free fingertip lift wells elevates brush handles 5.3 mm above graphite dust "
    "and rinse water for instant sink cleaning."
)
RIFFS_CONSIDERED = [
    {
        "name": CHOSEN_RIFF_TITLE,
        "hook": (
            "16 CW + 16 CCW diamond-rib hyperboloid outer lattice (<=34.8 deg helix, 0% overhangs) "
            "spaced 2.8-5.2 mm radially over a 32-flute contrast-color solid core liner for true "
            "optical-ambiguity & walking-parallax moire shimmer with zero AMS filament swaps, paired "
            "with 45-deg-ramped zero-overhang bayonet locks, 4 top-rim wet-brush rest saddles, a "
            "twist-lock 4-quadrant + central detail-brush halo divider, and a removable sunburst "
            "drip-drain coaster."
        ),
        "score_100": 96,
    },
    {
        "name": "Twist-Morphing Telescopic Iris-Aperture Helical Pen Cup",
        "hook": (
            "Rotating the outer counter-helical lattice sleeve drives 3 helical cam followers to "
            "open/close an internal 6-blade stepped iris diaphragm that cinches around narrow "
            "paintbrushes or widens for chunky markers — impressive mechanical hook, but requires "
            "either disallowed PIP assemblies or 6+ small pivot blades that complicate assembly "
            "and risk pinching delicate watercolor bristles."
        ),
        "score_100": 85,
    },
    {
        "name": "Dual-Wall Counter-Spiral Stackable Modular Brush Tower",
        "hook": (
            "Shorter 72 mm counter-twisted cylindrical lattice modules with twist-stackable bayonet "
            "rims so makers can stack 2-3 contrasting pots into a tiered pen/brush/paperclip totem — "
            "flexible modular utility, but horizontal seam rings break the continuous 112 mm "
            "hyperboloid optical moire illusion and raise center-of-gravity wobble when stacked."
        ),
        "score_100": 81,
    },
]

# ===========================================================================
# Master Parametric Engineering Constants (All dimensions in mm & degrees)
# ===========================================================================
# Global envelope
R_OUTER_MAX = 47.00          # Ø94.00 mm OD
H_ASSEMBLED = 118.20         # Z_asm = 0.00..118.20 mm

# Inner Moire Core & Weighted Base (MW248_02, Z_asm = 0.00..111.60 mm)
# Stepped Coaxial Drop-In Cascade:
#   R_JOURNAL (38.80) < R_LOWER_BARREL (39.12) < R_SHELL_LUG_IN (39.40) < R_RIB_IN_WAIST (39.60)
#   -> Outer lattice shell glides straight down unobstructed from Z=+120 mm to Z=4.76 mm!
Z_PLINTH_TOP = 4.50          # Base plinth top terrace
Z_CORE_FLOOR = 6.00          # Solid weighted waterproof floor thickness (5.28 mm above Maker's Mark)
Z_CORE_TOP = 111.60          # Top rim of inner core (gives beefy 1.88 mm solid retaining lip above upper pocket)
R_CORE_BORE = 32.60          # Ø65.20 mm interior cavity
R_LOWER_BARREL = 39.12       # Lower bayonet barrel OD radius (wall = 6.52 mm solid)
R_LOWER_HOOD = 42.12         # Lower bayonet hood & buttress OD radius (3.00 mm radial hood)
Z_HOOD_BEVEL_BOT = 8.50      # Lower hood 45-deg bevel start (R=39.12 -> R=42.12 at Z=11.50)
Z_HOOD_BEVEL_TOP = 11.50
Z_PEDESTAL_TOP = 13.00       # Top of lower bayonet pedestal
Z_FLUTE_BOT = 18.32          # 45-deg taper (42.12 - 36.80 = 5.32 -> 13.00 + 5.32 = 18.32)
Z_FLUTE_TOP = 100.80         # Top of 32 vertical optical moire flutes
R_FLUTE_CREST = 36.80        # Deep 1.60 mm peak-to-valley moire contrast flutes
R_FLUTE_VALLEY = 35.20       # Wall = 35.20 - 32.60 = 2.60 mm solid waterproof core
N_MOIRE_FLUTES = 32
R_JOURNAL = 38.80            # Ø77.60 mm upper coaxial journal (3.80 mm solid wall outside upper pocket!)
Z_JOURNAL_BOT = 102.80       # Upper 45-deg flare: (100.80 - 1.60) + (38.80 - 35.20) = 102.80

# Outer Counter-Helix Lattice Shell (MW248_01, Z_asm = 4.76..118.20 -> Z_shell = 0.00..113.44 mm)
Z_SHELL_OFFSET = 4.76        # 0.26 mm axial seating gap above Z_PLINTH_TOP = 4.50
H_SHELL = H_ASSEMBLED - Z_SHELL_OFFSET  # 113.44 mm
R_SHELL_BOT_BORE = 42.40     # 0.28 mm radial gap to R_LOWER_HOOD = 42.12
R_SHELL_LUG_IN = 39.40       # 0.28 mm radial gap to R_LOWER_BARREL = 39.12 (+0.60 mm clearance past R_JOURNAL!)
Z_SHELL_LUG_FLAT = 3.60      # Z_asm = 4.76..8.36 mm (45-deg bevel Z_shell=3.60..6.60 -> Z_asm=8.36..11.36)
Z_SHELL_BOT_COLLAR = 11.50   # Bottom collar height in shell coords (Z_asm = 16.26)
Z_SHELL_LAT_TOP = 99.60      # Top of lattice / base of 45-deg top collar flare (Z_asm = 104.36)
R_SHELL_TOP_BORE = 39.08     # 0.28 mm radial coaxial slip fit around R_JOURNAL = 38.80
SADDLE_WIDTH_MM = 15.00
SADDLE_DEPTH_MM = 2.90       # Saddle floor Z_asm = 115.30 (0.70 mm above divider top Z_asm = 114.60)

# Hyperboloid counter-helix ribs
N_RIBS_EACH = 16             # 16 CW + 16 CCW = 32 crossing ribs
TWIST_DEG = 78.75            # 3.5 * 22.5 deg -> exact 7 stacked diamond tiers
RIB_RADIAL_W = 3.80          # hr = 1.90 mm
RIB_TANG_W = 3.40            # ht = 1.70 mm
R_RIB_OUT_END = 46.60        # Ø93.20 ends -> R_center_end = 44.70, R_in_end = 42.80 (6.00 mm air gap)
R_RIB_OUT_WAIST = 43.40      # Ø86.80 sculpted waist -> R_center_waist = 41.50, R_in_waist = 39.60 (+0.80 mm drop-in clr, 2.80 mm air gap)
R_RIB_C_END = R_RIB_OUT_END - 0.5 * RIB_RADIAL_W       # 44.70 mm
R_RIB_C_WAIST = R_RIB_OUT_WAIST - 0.5 * RIB_RADIAL_W   # 41.50 mm

# Lower 3-Lug Bayonet Angular Spec (Locked at 0 / 120 / 240 deg -> cutaway Y=0 slices right through lug #0!)
LOWER_LUG_ARC_DEG = 26.0
LOWER_GATE_ARC_DEG = 30.0
LOWER_TWIST_LOCK_DEG = 30.0  # CW rotation (-30 deg) from Entry (+30 deg) to Locked (0 deg)
LOWER_STOP_CLR_DEG = 0.42    # 0.289 mm at R=39.40, 0.309 mm at R=42.12

# Upper 4-Ear Twist-Lock Divider (MW248_03, printed INVERTED: Z_print = 114.60 - Z_asm)
Z_DIV_ASM_TOP = 114.60       # 0.70 mm below wet-brush saddles (Z_asm=115.30)
Z_DIV_ASM_BOT = 14.06        # 0.30 mm above sunburst coaster ribs (Z_asm=13.76)
H_DIV = Z_DIV_ASM_TOP - Z_DIV_ASM_BOT  # 100.54 mm
DIV_COLLAR_THICK = 2.74      # Z_asm = 111.86..114.60 -> 0.26 mm axial seating gap above Z_CORE_TOP=111.60
R_DIV_COLLAR_OUT = 37.60     # Ø75.20 mm OD (1.48 mm radial separation from outer shell R=39.08; reveals 1.20 mm gold rim)
R_DIV_SLEEVE_OUT = 32.32     # 0.28 mm radial gap to R_CORE_BORE = 32.60
R_DIV_SLEEVE_IN = 30.10      # 2.22 mm solid sleeve wall
H_DIV_SLEEVE = 14.50         # Z_print = 0.00..14.50 mm
R_DIV_EAR_OUT = 34.72        # 0.28 mm radial gap to R_UPPER_POCKET = 35.00
R_UPPER_POCKET = 35.00       # 3.80 mm solid gold core wall behind pocket!
DIV_EAR_Z_P0 = 5.40          # 45-deg lower ramp in print: Z_print = 5.40..7.80 (Z_asm = 109.20..106.80)
DIV_EAR_Z_P1 = 7.80          # Flat land: Z_print = 7.80..10.00 (Z_asm = 106.80..104.60)
DIV_EAR_Z_P2 = 10.00         # 45-deg upper ramp in print: Z_print = 10.00..12.40 (Z_asm = 104.60..102.20)
DIV_EAR_Z_P3 = 12.40
UPPER_EAR_ARC_DEG = 16.0
UPPER_GATE_ARC_DEG = 20.0
UPPER_TWIST_LOCK_DEG = 22.5  # CW rotation (-22.5 deg) from Entry (+22.5 deg) to Locked (0 deg)
UPPER_STOP_CLR_DEG = 0.48    # 0.291 mm at R=34.72, 0.271 mm at R=32.32
R_HALO_OUT = 11.20           # Ø22.40 mm OD
R_HALO_IN = 9.20             # Ø18.40 mm ID (2.00 mm wall)
BLADE_THICK = 2.60

# Sunburst Drip-Drain Coaster (MW248_04, Z_asm = 6.26..13.76 -> Z_print = 0.00..7.50 mm)
Z_COASTER_OFFSET = 6.26      # 0.26 mm axial gap above Z_CORE_FLOOR = 6.00
H_COASTER = 7.50             # Z_asm top = 13.76 (0.30 mm below divider bottom Z_asm = 14.06)
R_COASTER_OUT = 32.32        # Ø64.64 mm OD (0.28 mm radial gap to R_CORE_BORE = 32.60)
COASTER_FLOOR_H = 2.20       # Solid dust & rinse-water catch floor + 2.20x45 deg perimeter bevel
N_SUNBURST_SLOTS = 16        # 16-fold radial grid with ribs at 45 & 225 deg omitted -> 14 ribs + 2 wide finger-scoop wells!
COASTER_RIB_W = 2.20
R_CRADLE_OUT = 9.00          # Ø18.00 mm detail-brush handle cradle ring
R_CRADLE_IN = 7.00


# ===========================================================================
# Low-Level Exact Procedural Geometry Helpers
# ===========================================================================
def revolve_full(rz_pts: list[tuple[float, float]], segs: int = 256) -> mf.Manifold:
    """Revolve a 2D (R, Z) polygon a full 360 degrees around the Z axis."""
    cs = mf.CrossSection([[(float(r), float(z)) for r, z in rz_pts]])
    return mf.Manifold.revolve(cs, int(segs), 360.0)


def revolve_sector(
    rz_pts: list[tuple[float, float]],
    a_deg: float,
    b_deg: float,
    segs_per_360: int = 288,
) -> mf.Manifold:
    """Revolve a 2D (R, Z) polygon across exact polar angle range [a_deg, b_deg]."""
    span = float(b_deg - a_deg)
    assert span > 0.0, f"Invalid sector span [{a_deg}, {b_deg}]"
    segs = max(12, int(math.ceil(span * segs_per_360 / 360.0)))
    cs = mf.CrossSection([[(float(r), float(z)) for r, z in rz_pts]])
    return mf.Manifold.revolve(cs, segs, span).rotate([0.0, 0.0, float(a_deg)])


def make_fluted_prism(
    r_mid: float,
    r_amp: float,
    n_flutes: int,
    z0: float,
    z1: float,
    pts_per_flute: int = 14,
    phase_rad: float = 0.0,
) -> mf.Manifold:
    """Extrude a smooth cosine-fluted cylindrical prism from z0 to z1."""
    n_pts = int(n_flutes * pts_per_flute)
    ang = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    rad = r_mid + r_amp * np.cos(n_flutes * ang + phase_rad)
    poly = [(float(r * math.cos(a)), float(r * math.sin(a))) for r, a in zip(rad, ang)]
    cs = mf.CrossSection([poly])
    return mf.Manifold.extrude(cs, float(z1 - z0)).translate([0.0, 0.0, float(z0)])


def _hyperboloid_r_center(t: float) -> float:
    """One-sheet hyperboloid centerline radius for normalized height t in [0, 1]."""
    s = 2.0 * t - 1.0
    return math.sqrt(R_RIB_C_WAIST * R_RIB_C_WAIST + (R_RIB_C_END * R_RIB_C_END - R_RIB_C_WAIST * R_RIB_C_WAIST) * s * s)


def _loft_closed_tube(rings: np.ndarray, name: str) -> mf.Manifold:
    """
    Build a watertight closed 2-manifold tube from an array of cross-section rings
    shaped `(n_slices, n_ring, 3)` (CCW when viewed from +Z along the sweep).
    """
    n_s, n_r, _ = rings.shape
    verts_list = [rings.reshape(-1, 3)]
    c_bot = rings[0].mean(axis=0, keepdims=True)
    c_top = rings[-1].mean(axis=0, keepdims=True)
    idx_bot = n_s * n_r
    idx_top = n_s * n_r + 1
    verts = np.vstack([verts_list[0], c_bot, c_top])

    tris_list = []
    # Side quads between consecutive slices
    s_idx = np.arange(n_s - 1, dtype=np.int64)[:, None]
    r_idx = np.arange(n_r, dtype=np.int64)[None, :]
    r_next = (r_idx + 1) % n_r

    i00 = s_idx * n_r + r_idx
    i01 = s_idx * n_r + r_next
    i10 = (s_idx + 1) * n_r + r_idx
    i11 = (s_idx + 1) * n_r + r_next

    t1 = np.stack([i00, i01, i11], axis=-1).reshape(-1, 3)
    t2 = np.stack([i00, i11, i10], axis=-1).reshape(-1, 3)
    tris_list.extend([t1, t2])

    # Bottom cap (-Z normal)
    rb = np.arange(n_r, dtype=np.int64)
    rb_next = (rb + 1) % n_r
    tb = np.stack([np.full(n_r, idx_bot), rb_next, rb], axis=-1)
    tris_list.append(tb)

    # Top cap (+Z normal)
    base_top = (n_s - 1) * n_r
    tt = np.stack([np.full(n_r, idx_top), base_top + rb, base_top + rb_next], axis=-1)
    tris_list.append(tt)

    tris = np.vstack(tris_list)
    return qa.verts_tris_to_manifold(verts, tris, name=name)


def build_hyperboloid_rib(theta0_deg: float, direction: int, n_slices: int = 68) -> mf.Manifold:
    """
    Build one chamfered-diamond cross-section counter-helical hyperboloid rib.
    Cross-section spans exactly 3.80 mm radial x 3.40 mm tangential with crisp
    0.42 mm micro-chamfered ridge lands (8 vertices per ring, <= 34.2 deg overhang).
    """
    # Extend slightly into bottom and top collars for guaranteed solid boolean overlap
    t_vals = np.linspace(-0.022, 1.022, n_slices)
    z_span = Z_SHELL_LAT_TOP - Z_SHELL_BOT_COLLAR  # 90.70 mm

    hr = 0.5 * RIB_RADIAL_W   # 1.90 mm
    ht = 0.5 * RIB_TANG_W     # 1.70 mm
    ft = 0.21                 # 0.42 mm tangential flat on inner/outer diamond apex
    fr = 0.18                 # 0.36 mm radial flat on side diamond apex

    # 8-point CCW chamfered diamond in local (dr, dt) mm around rib centerline
    profile_dr_dt = np.array(
        [
            (hr, -ft),
            (hr, +ft),
            (fr, +ht),
            (-fr, +ht),
            (-hr, +ft),
            (-hr, -ft),
            (-fr, -ht),
            (fr, -ht),
        ],
        dtype=np.float64,
    )

    rings = np.zeros((n_slices, len(profile_dr_dt), 3), dtype=np.float64)
    for idx, t in enumerate(t_vals):
        z = Z_SHELL_BOT_COLLAR + t * z_span
        rc = _hyperboloid_r_center(t)
        th_c = math.radians(theta0_deg + direction * TWIST_DEG * t)
        for j, (dr, dt) in enumerate(profile_dr_dt):
            r = rc + dr
            th = th_c + (dt / rc)
            rings[idx, j, 0] = r * math.cos(th)
            rings[idx, j, 1] = r * math.sin(th)
            rings[idx, j, 2] = z

    return _loft_closed_tube(rings, name=f"rib_{direction}_{theta0_deg:.1f}")


def build_gothic_crown_spandrel(theta_node_deg: float, n_slices: int = 20) -> mf.Manifold:
    """
    Build one self-supporting gothic-arch crown spandrel web filling the top V-valley
    between t = 6/7 (crossing node) and t = 1.0 (top collar ring). Recessed 0.40 mm
    behind the outer & inner diamond rib crests so the counter-helix tracery stays
    proud in architectural relief while guaranteeing 0.00% horizontal overhangs!
    """
    t0 = 6.0 / 7.0 + 0.004   # Starts buried cleanly inside the crossing node at t=6/7
    t1 = 1.022               # Extends ~1.9 mm cleanly into the solid 45-deg top collar keel
    t_vals = np.linspace(t0, t1, n_slices)
    z_span = Z_SHELL_LAT_TOP - Z_SHELL_BOT_COLLAR
    n_arc = 15               # High-res arc eliminates chord sagitta slivers under top collar

    rings = np.zeros((n_slices, 2 * n_arc, 3), dtype=np.float64)
    for i, t in enumerate(t_vals):
        z = Z_SHELL_BOT_COLLAR + t * z_span
        rc = _hyperboloid_r_center(t)
        r_out = rc + (0.5 * RIB_RADIAL_W - 0.40)   # 46.20 at t=1.0
        r_in = rc - (0.5 * RIB_RADIAL_W - 0.40)    # 43.20 at t=1.0
        # Half-angle widens smoothly along the two diverging ribs; +1.35 deg overlap ensures continuous ring at t=1.0
        half_ang = TWIST_DEG * (t - 6.0 / 7.0) + 1.35
        angs = np.linspace(
            math.radians(theta_node_deg - half_ang),
            math.radians(theta_node_deg + half_ang),
            n_arc,
        )
        # CCW ring: outer arc (low->high angle), then inner arc (high->low angle)
        for j in range(n_arc):
            rings[i, j, 0] = r_out * math.cos(angs[j])
            rings[i, j, 1] = r_out * math.sin(angs[j])
            rings[i, j, 2] = z
        for j in range(n_arc):
            a = angs[n_arc - 1 - j]
            rings[i, n_arc + j, 0] = r_in * math.cos(a)
            rings[i, n_arc + j, 1] = r_in * math.sin(a)
            rings[i, n_arc + j, 2] = z

    return _loft_closed_tube(rings, name=f"spandrel_{theta_node_deg:.1f}")


# ===========================================================================
# Part 1: MW248_01_Outer_CounterHelix_Lattice_Shell.stl
# ===========================================================================
def build_outer_lattice_shell() -> mf.Manifold:
    """
    Build Outer Counter-Helix Hyperboloid Lattice Shell in print pose (Z_shell = 0..111.24 mm).
    In local coords (= Unlocked Entry Pose):
      - 3 internal bayonet lugs sit at +30, +150, +270 deg (26 deg arc).
      - 4 wet-brush rest saddles sit at 75, 165, 255, 345 deg (so rotating -30 deg CW into
        Locked Assembled Pose places lugs at 0/120/240 deg and saddles at 45/135/225/315 deg!).
    """
    # 1. Bottom solid collar (Z_shell = 0.00..11.50 mm, R_bore = 42.40, 1.2x45 deg foot bevel)
    bot_collar_rz = [
        (R_SHELL_BOT_BORE, 0.0),
        (R_OUTER_MAX - 1.20, 0.0),               # 45.80 mm on build plate
        (R_OUTER_MAX, 1.20),                     # 1.2x45 deg foot chamfer
        (R_OUTER_MAX, Z_SHELL_BOT_COLLAR - 0.80),
        (R_RIB_OUT_END, Z_SHELL_BOT_COLLAR - 0.40),
        (R_RIB_OUT_END - 0.40, Z_SHELL_BOT_COLLAR),
        (R_RIB_C_END - 0.5 * RIB_RADIAL_W, Z_SHELL_BOT_COLLAR),  # 42.80 mm matches lattice inner end
        (R_SHELL_BOT_BORE, Z_SHELL_BOT_COLLAR - 0.40),
    ]
    bot_collar = revolve_full(bot_collar_rz, segs=256)

    # 2. Three build-plate-flush internal bayonet lugs (+30, +150, +270 deg, 26 deg arc)
    #    R_in = 39.40 mm, flat Z=0..3.60 mm, 45-deg locking bevel Z=3.60..6.60 mm to R=42.40
    lug_rz = [
        (R_SHELL_LUG_IN, 0.0),
        (R_SHELL_BOT_BORE + 0.80, 0.0),          # Embed 0.80 mm inside collar wall
        (R_SHELL_BOT_BORE + 0.80, Z_SHELL_LUG_FLAT + 3.80),
        (R_SHELL_BOT_BORE, Z_SHELL_LUG_FLAT + 3.00),  # (42.40, 6.60)
        (R_SHELL_LUG_IN, Z_SHELL_LUG_FLAT),           # (39.40, 3.60) -> exact 45-deg bevel
    ]
    lugs = []
    half_lug = 0.5 * LOWER_LUG_ARC_DEG
    for k in range(3):
        c_deg = LOWER_TWIST_LOCK_DEG + k * 120.0  # +30, +150, +270 deg
        lugs.append(revolve_sector(lug_rz, c_deg - half_lug, c_deg + half_lug, segs_per_360=288))

    # 3. Top solid collar (Z_shell = 99.60..113.44 mm)
    #    Uses a 45-deg self-supporting V-keel buried inside the spandrel/rib ring (R_RIB_C_END=44.70)
    #    so ZERO horizontal underside ledges exist anywhere! Flares cleanly at exact 45 deg inward to
    #    coaxial centering journal bore R=39.08 (Z_shell=104.02..112.44 -> Z_asm=108.78..111.60 = 2.82 mm
    #    full coaxial engagement on core journal R=38.80!) and outward at 45 deg to R=47.00.
    z_keel = Z_SHELL_LAT_TOP - 1.20                        # 98.40 mm (buried inside ribs + spandrels)
    dz_out_bevel = R_OUTER_MAX - R_RIB_C_END               # 2.30 mm -> Z_shell=100.70 (exact 45 deg)
    dz_in_bevel = R_RIB_C_END - R_SHELL_TOP_BORE           # 5.62 mm -> Z_shell=104.02 (exact 45 deg)
    top_collar_rz = [
        (R_RIB_C_END, z_keel),                             # 45-deg V-keel apex (zero flat bottom cap!)
        (R_OUTER_MAX, z_keel + dz_out_bevel),              # (47.00, 100.70) exact 45-deg outward flare
        (R_OUTER_MAX, H_SHELL - 1.40),
        (R_OUTER_MAX - 1.40, H_SHELL),                     # 1.4x45 deg top outer bevel
        (R_SHELL_TOP_BORE + 1.00, H_SHELL),
        (R_SHELL_TOP_BORE, H_SHELL - 1.00),                # 1.0x45 deg inner entry bevel
        (R_SHELL_TOP_BORE, z_keel + dz_in_bevel),          # (39.08, 104.02) coaxial journal bore (2.82 mm engagement)
    ]
    top_collar = revolve_full(top_collar_rz, segs=256)

    # 4. 16 CW + 16 CCW hyperboloid ribs + 16 gothic-arch crown spandrels
    solids: list[mf.Manifold] = [bot_collar, top_collar] + lugs
    pitch_deg = 360.0 / N_RIBS_EACH  # 22.5 deg
    for i in range(N_RIBS_EACH):
        th0 = i * pitch_deg
        solids.append(build_hyperboloid_rib(th0, +1))
        solids.append(build_hyperboloid_rib(th0, -1))
        solids.append(build_gothic_crown_spandrel(th0))

    shell = mf.Manifold.batch_boolean(solids, mf.OpType.Add)

    # 5. Subtract 4 deep sculpted concave wet-brush rest saddles (75, 165, 255, 345 deg local ->
    #    45, 135, 225, 315 deg in Locked Assembled Pose!).
    #    15.0 mm wide x 2.90 mm deep -> cylinder radius R_sad = (7.5^2 + 2.9^2)/(2*2.9) = 11.15 mm
    r_sad = (0.25 * SADDLE_WIDTH_MM**2 + SADDLE_DEPTH_MM**2) / (2.0 * SADDLE_DEPTH_MM)  # 11.15 mm
    z_sad_floor = H_SHELL - SADDLE_DEPTH_MM  # 110.54 mm (Z_asm = 115.30 mm, +0.70 mm above divider!)
    z_sad_axis = z_sad_floor + r_sad         # 121.69 mm

    saddle_cutters = []
    # Horizontal cylinder along +X centered at (R=43.0, 0, z_sad_axis), length 20 mm
    base_cyl = (
        mf.Manifold.cylinder(20.0, r_sad, r_sad, 72, center=True)
        .rotate([0.0, 90.0, 0.0])
        .translate([43.0, 0.0, z_sad_axis])
    )
    for k in range(4):
        ang_local = 45.0 + LOWER_TWIST_LOCK_DEG + k * 90.0  # 75, 165, 255, 345 deg
        saddle_cutters.append(base_cyl.rotate([0.0, 0.0, ang_local]))

    shell = shell - mf.Manifold.batch_boolean(saddle_cutters, mf.OpType.Add)
    return qa.ground_manifold(shell, center_xy=True)


# ===========================================================================
# Part 2: MW248_02_Inner_Moire_Core_DripBase.stl
# ===========================================================================
def build_inner_moire_core(work_dir: Path) -> mf.Manifold:
    """
    Build Inner Solid Contrast-Color Moiré Core & Weighted Drip-Catcher Base
    (Z = 0.00..110.20 mm, prints upright flat on Z=0 with centered 22.0 mm
    @CosplayDad3D Foundry Maker's Mark shield debossed 0.72 mm on Z=0 underside).
    """
    # 1. Weighted chamfered plinth base (Z=0..4.50 mm, 1.4x45 deg bottom bevel + 32 micro-flutes)
    plinth_rz = [
        (0.0, 0.0),
        (R_OUTER_MAX - 1.40, 0.0),          # 45.60 mm on bed
        (R_OUTER_MAX, 1.40),                # 1.4x45 deg bottom bevel
        (R_OUTER_MAX, Z_PLINTH_TOP - 0.35),
        (R_OUTER_MAX - 0.35, Z_PLINTH_TOP),
        (0.0, Z_PLINTH_TOP),
    ]
    plinth_raw = revolve_full(plinth_rz, segs=256)
    plinth_flute_mask = make_fluted_prism(
        r_mid=R_OUTER_MAX - 0.22,
        r_amp=0.22,
        n_flutes=N_MOIRE_FLUTES,
        z0=-0.5,
        z1=Z_PLINTH_TOP + 0.5,
        pts_per_flute=12,
    )
    plinth = plinth_raw ^ plinth_flute_mask

    # 2. Lower bayonet pedestal + 45-deg inward transition to 32-flute optical core
    #    Start full 360 deg at R=42.12 (Z=4.0..13.0), then 45-deg taper to R=36.40 at Z=18.72.
    #    We will then subtract the 3 vertical entry gates & 3 45-deg locking hood undercuts!
    z_cone_valley = Z_PEDESTAL_TOP + (R_LOWER_HOOD - R_FLUTE_VALLEY)  # 13.00 + 5.72 = 18.72 mm
    pedestal_rz = [
        (0.0, Z_PLINTH_TOP - 0.50),
        (R_LOWER_HOOD, Z_PLINTH_TOP - 0.50),
        (R_LOWER_HOOD, Z_PEDESTAL_TOP),
        (R_FLUTE_VALLEY, z_cone_valley),
        (0.0, z_cone_valley),
    ]
    pedestal_blank = revolve_full(pedestal_rz, segs=288)

    # Subtract 3 vertical entry gates (+15..+45 deg, +120, +240) and 3 locking hood undercuts (-13.42..+15 deg)
    gate_cutters: list[mf.Manifold] = []
    half_gate = 0.5 * LOWER_GATE_ARC_DEG   # 15.0 deg
    half_lug = 0.5 * LOWER_LUG_ARC_DEG     # 13.0 deg
    gate_rz = [
        (R_LOWER_BARREL, Z_PLINTH_TOP),
        (R_LOWER_HOOD + 2.0, Z_PLINTH_TOP),
        (R_LOWER_HOOD + 2.0, z_cone_valley + 0.5),
        (R_LOWER_BARREL, z_cone_valley + 0.5),
    ]
    # Undercut below 45-deg locking hood ramp: Z < 8.50 + (R - 39.12) for R in [39.12, 42.12]
    # Extend radially past 42.12 along the exact same 45-deg line so no coplanar sliver remains!
    r_ext = R_LOWER_HOOD + 2.0
    z_ext = Z_HOOD_BEVEL_BOT + (r_ext - R_LOWER_BARREL)
    hood_undercut_rz = [
        (R_LOWER_BARREL, Z_PLINTH_TOP),
        (r_ext, Z_PLINTH_TOP),
        (r_ext, z_ext),
        (R_LOWER_BARREL, Z_HOOD_BEVEL_BOT),
    ]
    for k in range(3):
        base_lock_deg = k * 120.0
        gate_c = base_lock_deg + LOWER_TWIST_LOCK_DEG  # +30, +150, +270 deg
        gate_cutters.append(
            revolve_sector(gate_rz, gate_c - half_gate, gate_c + half_gate, segs_per_360=288)
        )
        # Hood undercut runs from CW hard-stop (-13.42 deg) to gate edge (+15 deg + 1 deg overlap)
        a_hood = base_lock_deg - (half_lug + LOWER_STOP_CLR_DEG)
        b_hood = gate_c - half_gate + 1.0
        gate_cutters.append(revolve_sector(hood_undercut_rz, a_hood, b_hood, segs_per_360=288))

    pedestal = pedestal_blank - mf.Manifold.batch_boolean(gate_cutters, mf.OpType.Add)

    # 3. 32-flute vertical optical parallax moire cylinder (Z = 16.5..102.0 mm, R = 36.40..37.60)
    moire_cyl = make_fluted_prism(
        r_mid=0.5 * (R_FLUTE_CREST + R_FLUTE_VALLEY),   # 37.00 mm
        r_amp=0.5 * (R_FLUTE_CREST - R_FLUTE_VALLEY),   # 0.60 mm
        n_flutes=N_MOIRE_FLUTES,
        z0=Z_FLUTE_BOT - 1.50,
        z1=Z_FLUTE_TOP + 1.20,
        pts_per_flute=14,
    )

    # 4. Upper 45-deg outward flare (Z=100.00..105.20) + Ø83.20 mm coaxial journal (Z=105.20..110.20)
    z_flare_valley = Z_FLUTE_TOP - (R_FLUTE_CREST - R_FLUTE_VALLEY)  # 100.00 mm
    upper_collar_rz = [
        (0.0, z_flare_valley),
        (R_FLUTE_VALLEY, z_flare_valley),       # (36.40, 100.00) -> passes (37.60, 101.20) at 45 deg
        (R_JOURNAL, Z_JOURNAL_BOT),             # (41.60, 105.20)
        (R_JOURNAL, Z_CORE_TOP - 0.60),         # (41.60, 109.60)
        (R_JOURNAL - 0.60, Z_CORE_TOP),         # 0.6x45 deg lead-in bevel at top outer lip
        (0.0, Z_CORE_TOP),
    ]
    upper_collar = revolve_full(upper_collar_rz, segs=288)

    body = mf.Manifold.batch_boolean([plinth, pedestal, moire_cyl, upper_collar], mf.OpType.Add)

    # 5. Subtract smooth snag-free Ø68.00 mm interior cavity + 2.0x45 deg sanitary floor bevel
    cavity_rz = [
        (0.0, Z_CORE_FLOOR),
        (R_CORE_BORE - 2.00, Z_CORE_FLOOR),     # (32.00, 6.00)
        (R_CORE_BORE, Z_CORE_FLOOR + 2.00),     # (34.00, 8.00) -> 2.0x45 deg sanitary floor bevel
        (R_CORE_BORE, Z_CORE_TOP - 0.40),       # (34.00, 109.80)
        (R_CORE_BORE + 0.40, Z_CORE_TOP),       # 0.4x45 deg inner rim chamfer
        (R_CORE_BORE + 0.40, Z_CORE_TOP + 2.00),
        (0.0, Z_CORE_TOP + 2.00),
    ]
    cavity = revolve_full(cavity_rz, segs=288)

    # 6. Subtract 4 internal 45-deg-ramped upper twist-lock bayonet pockets (Z=102.04..109.32)
    #    Floor plane: Z - R = 69.44  -> at R=32.60, Z=102.04; at R=35.00, Z=104.44 (0.311 mm normal clr)
    #    Hood ceiling plane: Z + R = 141.92 -> at R=35.00, Z=106.92; at R=32.60, Z=109.32 (0.283 mm normal clr)
    #    Leaves a beefy 1.88 mm solid vertical rim lip above pocket (Z=109.32..111.20) + 3.80 mm outer wall!
    r_in_cut = R_CORE_BORE - 1.50               # 31.10 (inside cavity, no coplanar faces)
    z_floor_in = 69.44 + r_in_cut               # 100.54
    z_floor_out = 69.44 + R_UPPER_POCKET        # 104.44
    z_ceil_out = 141.92 - R_UPPER_POCKET        # 106.92
    z_ceil_in = 141.92 - r_in_cut               # 110.82

    up_gate_rz = [
        (r_in_cut, z_floor_in),
        (R_UPPER_POCKET, z_floor_out),
        (R_UPPER_POCKET, Z_CORE_TOP + 2.00),
        (r_in_cut, Z_CORE_TOP + 2.00),
    ]
    up_pocket_rz = [
        (r_in_cut, z_floor_in),
        (R_UPPER_POCKET, z_floor_out),
        (R_UPPER_POCKET, z_ceil_out),
        (r_in_cut, z_ceil_in),
    ]
    upper_cutters: list[mf.Manifold] = [cavity]
    half_ugate = 0.5 * UPPER_GATE_ARC_DEG       # 10.0 deg
    half_uear = 0.5 * UPPER_EAR_ARC_DEG         # 8.0 deg
    for k in range(4):
        base_lock = k * 90.0
        ugate_c = base_lock + UPPER_TWIST_LOCK_DEG  # +22.5, +112.5, +202.5, +292.5 deg
        upper_cutters.append(
            revolve_sector(up_gate_rz, ugate_c - half_ugate, ugate_c + half_ugate, segs_per_360=288)
        )
        # Locking pocket runs CW from gate edge (+12.5 + 1.0 deg overlap) to CW hard-stop (-8.46 deg)
        a_pock = base_lock - (half_uear + UPPER_STOP_CLR_DEG)
        b_pock = ugate_c - half_ugate + 1.0
        upper_cutters.append(revolve_sector(up_pocket_rz, a_pock, b_pock, segs_per_360=288))

    core = body - mf.Manifold.batch_boolean(upper_cutters, mf.OpType.Add)

    # 7. Subtract centered 22.0 mm @CosplayDad3D Primary Armorer's Shield Maker's Mark
    #    debossed 0.72 mm on Z = 0 underside (rotated 180 deg around X so it reads left-to-right
    #    when viewed from underneath!).
    tmp_mark_stl = work_dir / "_tmp_mw248_maker_mark_cutter.stl"
    write_vgroove_cutter_stl(
        tmp_mark_stl,
        kind="full",
        shield_width_mm=22.0,
        max_depth_mm=0.72,
        grid_step_mm=0.16,
    )
    tm_mark = trimesh.load_mesh(str(tmp_mark_stl), force="mesh")
    m_mark = qa.verts_tris_to_manifold(
        np.asarray(tm_mark.vertices, dtype=np.float64),
        np.asarray(tm_mark.faces, dtype=np.int64),
        name="cosplaydad_maker_mark_22mm",
    )
    # Rotate 180 deg about X: Z_front (-0.72) -> +0.72 into solid floor; air (+0.55) -> -0.55 below bed
    m_mark_underside = m_mark.rotate([180.0, 0.0, 0.0])
    core = core - m_mark_underside
    try:
        tmp_mark_stl.unlink(missing_ok=True)
    except OSError:
        pass

    return qa.ground_manifold(core, center_xy=True)


# ===========================================================================
# Part 3: MW248_03_TwistLock_4Quad_Brush_Divider.stl
# ===========================================================================
def _build_single_divider_blade_bd() -> mf.Manifold:
    """
    Build one chamfered quadrant partition blade along +X in inverted print coords
    (Z_print = 0.00..99.54 mm) using build123d BREP geometry with 2 tiers of
    34.6-deg gothic diamond airflow windows & crisp 45-deg edge chamfers.
    """
    x_in = R_HALO_OUT - 0.60           # 10.60 mm (embeds 0.60 mm inside halo tube)
    x_out = R_DIV_SLEEVE_OUT           # 33.72 mm (exact 0.28 mm radial gap to core bore)
    length_x = x_out - x_in            # 23.12 mm
    cx_blade = 0.5 * (x_in + x_out)

    # Diamond airflow window parameters: center at R_mid = 21.76 mm, 5.60 half-width x 8.40 half-height
    # Overhang angle = atan(5.60 / 8.40) = 33.69 deg (< 45 deg -> 0% steep overhangs, 4.96 mm solid side webs!)
    r_win_c = 0.5 * (R_HALO_OUT + R_DIV_SLEEVE_OUT)  # 21.76 mm
    wx = 5.60
    hz = 8.40
    win_z_centers = (36.5, 68.5)

    with bd.BuildPart() as bp:
        with bd.Locations((cx_blade, 0.0, 0.5 * H_DIV)):
            bd.Box(length_x, BLADE_THICK, H_DIV)

        # Cut 2 tiers of 45-deg-safe diamond airflow windows through Y
        for zc in win_z_centers:
            with bd.BuildSketch(bd.Plane.XZ) as sk:
                bd.Polygon(
                    [
                        (r_win_c - wx, zc),
                        (r_win_c, zc + hz),
                        (r_win_c + wx, zc),
                        (r_win_c, zc - hz),
                    ]
                )
            bd.extrude(sk.sketch, amount=BLADE_THICK + 2.0, both=True, mode=bd.Mode.SUBTRACT)

        # Real BREP chamfers on outer radial spine (X == x_out) and top-in-print tip (Z == H_DIV)
        outer_vert_edges = bp.edges().filter_by(bd.Axis.Z).filter_by(
            lambda e: e.center().X > x_out - 0.05
        )
        if outer_vert_edges:
            bd.chamfer(outer_vert_edges, length=0.45)

        tip_edges = bp.edges().filter_by(
            lambda e: abs(e.center().Z - H_DIV) < 0.05 and abs(e.center().Y) > 0.5 * BLADE_THICK - 0.15
        )
        if tip_edges:
            bd.chamfer(tip_edges, length=0.55)

    return qa.bd_to_manifold(bp.part, tol=0.025, ang_tol=0.10, name="divider_blade")


def build_twist_brush_divider() -> mf.Manifold:
    """
    Build Twist-Lock 4-Quadrant Brush Divider in INVERTED print pose (Z_print = 0..99.54 mm).
    In inverted print coords:
      - Ears & blades sit at -22.5, +67.5, +157.5, +247.5 deg so flipping 180 deg about X
        places them at +22.5, +112.5, +202.5, +292.5 deg (Entry Pose), and then twisting CW
        (-22.5 deg) locks them cleanly at 0, 90, 180, 270 deg!
    """
    # 1. Top contrast collar flange + upper centering sleeve (Z_print = 0..12.00 mm)
    collar_rz = [
        (R_DIV_SLEEVE_IN + 0.40, 0.0),               # 31.90 (0.4x45 deg inner rim bevel)
        (R_DIV_COLLAR_OUT - 0.60, 0.0),              # 38.60 (0.6x45 deg outer rim bevel)
        (R_DIV_COLLAR_OUT, 0.60),                    # 39.20
        (R_DIV_COLLAR_OUT, DIV_COLLAR_THICK),        # 3.14 mm flange thickness
        (R_DIV_SLEEVE_OUT, DIV_COLLAR_THICK),        # Upward step in print pose (0% overhang!)
        (R_DIV_SLEEVE_OUT, H_DIV_SLEEVE),            # 12.00 mm
        (R_DIV_SLEEVE_IN + 0.60, H_DIV_SLEEVE),
        (R_DIV_SLEEVE_IN, H_DIV_SLEEVE - 0.60),
        (R_DIV_SLEEVE_IN, 0.40),
    ]
    collar_sleeve = revolve_full(collar_rz, segs=224)

    # 2. Central monolithic fine-detail brush halo tube (Ø22.40 OD / Ø18.40 ID, Z_print=0..99.54)
    halo_rz = [
        (R_HALO_IN + 0.45, 0.0),
        (R_HALO_OUT - 0.45, 0.0),
        (R_HALO_OUT, 0.45),
        (R_HALO_OUT, H_DIV - 0.45),
        (R_HALO_OUT - 0.45, H_DIV),
        (R_HALO_IN + 0.45, H_DIV),
        (R_HALO_IN, H_DIV - 0.45),
        (R_HALO_IN, 0.45),
    ]
    halo_tube = revolve_full(halo_rz, segs=160)

    # 3. 4 exterior 45-deg-ramped cam-bayonet locking ears
    #    R = 33.72 -> 36.12 via 45-deg ramps at Z_print = 4.52..6.92 & 8.80..11.20 mm
    r_ear_in = R_DIV_SLEEVE_OUT - 0.72               # Embed 0.72 mm inside sleeve
    ear_rz = [
        (r_ear_in, DIV_EAR_Z_P0 - 0.72),
        (R_DIV_SLEEVE_OUT, DIV_EAR_Z_P0),            # (33.72, 4.52)
        (R_DIV_EAR_OUT, DIV_EAR_Z_P1),               # (36.12, 6.92) -> exact 45-deg print ramp
        (R_DIV_EAR_OUT, DIV_EAR_Z_P2),               # (36.12, 8.80)
        (R_DIV_SLEEVE_OUT, DIV_EAR_Z_P3),            # (33.72, 11.20) -> exact 45-deg return ramp
        (r_ear_in, DIV_EAR_Z_P3 + 0.72),
    ]
    half_uear = 0.5 * UPPER_EAR_ARC_DEG              # 8.0 deg

    # 4. 4 chamfered quadrant partition blades
    blade_base = _build_single_divider_blade_bd()

    solids: list[mf.Manifold] = [collar_sleeve, halo_tube]
    for k in range(4):
        ang_print = -UPPER_TWIST_LOCK_DEG + k * 90.0  # -22.5, +67.5, +157.5, +247.5 deg
        solids.append(
            revolve_sector(ear_rz, ang_print - half_uear, ang_print + half_uear, segs_per_360=288)
        )
        solids.append(blade_base.rotate([0.0, 0.0, ang_print]))

    divider = mf.Manifold.batch_boolean(solids, mf.OpType.Add)
    return qa.ground_manifold(divider, center_xy=True)


# ===========================================================================
# Part 4: MW248_04_Sunburst_Drip_Drain_Coaster.stl
# ===========================================================================
def build_sunburst_drip_coaster() -> mf.Manifold:
    """
    Build removable Sunburst Drip-Drain Coaster (Ø67.44 OD x 7.50 H mm, prints upright on Z=0):
      - Solid 2.20 mm thick dust & rinse-water catch floor with 2.20x45 deg perimeter bevel
      - Subtle 1.20 mm perimeter drip-containment lip
      - 16 raised 45-deg-crested radial sunburst drain ribs (Z=2.20..7.50 mm)
      - Central Ø18.00 mm detail-brush handle cradle ring with 4 drain notches
      - 2 opposite 12 mm ergonomic finger-scoop lift notches (at 45 & 225 deg)
    """
    # 1. Solid catch floor + 2.20x45 deg perimeter bevel + subtle spill-catch lip
    base_rz = [
        (0.0, 0.0),
        (R_COASTER_OUT - COASTER_FLOOR_H, 0.0),       # 31.52 mm on bed (Z0_area = 3121 mm^2)
        (R_COASTER_OUT, COASTER_FLOOR_H),             # (33.72, 2.20) -> 2.20x45 deg bevel
        (R_COASTER_OUT, COASTER_FLOOR_H + 1.00),      # 3.20 mm outer lip
        (R_COASTER_OUT - 0.40, COASTER_FLOOR_H + 1.40),
        (R_COASTER_OUT - 1.30, COASTER_FLOOR_H + 1.40),
        (R_COASTER_OUT - 2.70, COASTER_FLOOR_H),      # 45-deg inner dish slope down to floor
        (0.0, COASTER_FLOOR_H),
    ]
    base_disk = revolve_full(base_rz, segs=224)

    # 2. Central Ø18.00 mm detail-brush handle cradle ring (Z=2.20..7.50 mm, chamfered rim)
    cradle_rz = [
        (R_CRADLE_IN, COASTER_FLOOR_H - 0.40),
        (R_CRADLE_OUT, COASTER_FLOOR_H - 0.40),
        (R_CRADLE_OUT, H_COASTER - 0.50),
        (R_CRADLE_OUT - 0.50, H_COASTER),
        (R_CRADLE_IN + 0.50, H_COASTER),
        (R_CRADLE_IN, H_COASTER - 0.50),
    ]
    cradle_ring = revolve_full(cradle_rz, segs=128)
    # 4 open radial drain notches (2.4 mm wide, Z=2.20..7.50) so rinse water never pools in center
    drain_slot_x = mf.Manifold.cube([2.0 * R_CRADLE_OUT + 2.0, 2.40, H_COASTER], center=True).translate(
        [0.0, 0.0, COASTER_FLOOR_H + 0.5 * H_COASTER]
    )
    drain_slot_y = drain_slot_x.rotate([0.0, 0.0, 90.0])
    cradle_ring = cradle_ring - (drain_slot_x + drain_slot_y)

    # 3. 14 raised 45-deg-crested radial sunburst drain ribs (16-fold grid at 0, 22.5, ... deg
    #    with ribs at 45 & 225 deg omitted so the two ergonomic finger-scoop lift wells sit in
    #    wide-open 45-deg bays with 4.00 mm clearance to nearest ribs — ZERO thin rib slivers!)
    rib_len = (R_COASTER_OUT - 0.80) - (R_CRADLE_OUT - 0.60)
    r_start = R_CRADLE_OUT - 0.60                             # 8.40 mm
    hw = 0.5 * COASTER_RIB_W                                  # 1.10 mm
    ch = 0.75                                                 # 0.75x45 deg crest chamfers -> 0.70 mm flat land
    with bd.BuildPart() as bp_rib:
        with bd.BuildSketch(bd.Plane.YZ.offset(r_start)) as sk:
            bd.Polygon(
                [
                    (-hw, COASTER_FLOOR_H - 0.40),
                    (+hw, COASTER_FLOOR_H - 0.40),
                    (+hw, H_COASTER - ch),
                    (+(hw - ch), H_COASTER),
                    (-(hw - ch), H_COASTER),
                    (-hw, H_COASTER - ch),
                ]
            )
        bd.extrude(sk.sketch, amount=rib_len)
        # Taper outer tip cleanly inward at ~26 deg so rib clears perimeter rim elegantly
        with bd.BuildSketch(bd.Plane.XZ) as sk_trim:
            bd.Polygon(
                [
                    (R_COASTER_OUT - 2.60, H_COASTER + 0.50),
                    (R_COASTER_OUT + 1.00, H_COASTER + 0.50),
                    (R_COASTER_OUT + 1.00, COASTER_FLOOR_H + 0.80),
                    (R_COASTER_OUT - 0.50, COASTER_FLOOR_H + 0.80),
                ]
            )
        bd.extrude(sk_trim.sketch, amount=COASTER_RIB_W + 2.0, both=True, mode=bd.Mode.SUBTRACT)

    rib_proto = qa.bd_to_manifold(bp_rib.part, tol=0.02, ang_tol=0.10, name="sunburst_rib")
    ribs = []
    for k in range(N_SUNBURST_SLOTS):
        ang_rib = k * (360.0 / N_SUNBURST_SLOTS)  # 0, 22.5, 45, ..., 337.5 deg
        if abs((ang_rib % 180.0) - 45.0) < 0.5:
            continue  # Leave 45 & 225 deg completely open for wide sliver-free fingertip scoops!
        ribs.append(rib_proto.rotate([0.0, 0.0, ang_rib]))

    coaster = mf.Manifold.batch_boolean([base_disk, cradle_ring] + ribs, mf.OpType.Add)

    # 4. Subtract 2 opposite Ø12.0 mm ergonomic finger-scoop lift notches (at 45 & 225 deg,
    #    down to Z = COASTER_FLOOR_H = 2.20 mm so floor stays 100% solid & leakproof, and
    #    4.00 mm clear of nearest ribs at 22.5/67.5/202.5/247.5 deg!)
    scoop_r = 6.00                                            # Ø12.0 mm finger scoop
    scoop_rad_pos = R_COASTER_OUT - 3.30                      # 29.02 mm
    scoop_cyl = mf.Manifold.cylinder(H_COASTER + 2.0, scoop_r, scoop_r, 64, center=False).translate(
        [scoop_rad_pos, 0.0, COASTER_FLOOR_H]
    )
    scoops = scoop_cyl.rotate([0.0, 0.0, 45.0]) + scoop_cyl.rotate([0.0, 0.0, 225.0])
    coaster = coaster - scoops

    return qa.ground_manifold(coaster, center_xy=True)


# ===========================================================================
# Extra Build-Plate Printability & Packing Audits (matches audit_3mf_build_plate.py)
# ===========================================================================
def compute_plate_printability_metrics(stl_path: Path) -> dict[str, Any]:
    """Compute exact tip-over ratio, >52-deg overhang %, and Z0 flat contact area."""
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    trimesh.repair.fix_normals(tm)
    v = np.asarray(tm.vertices, dtype=np.float64)
    fv = v[tm.faces]
    zmin = float(v[:, 2].min())
    zmax = float(v[:, 2].max())
    h = zmax - zmin

    # Flat PEI contact area (Z <= zmin + 0.25, nz < -0.95)
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (tm.face_normals[:, 2] < -0.95)
    z0_flat_area = float(tm.area_faces[flat_bot].sum())

    # Base span at Z <= zmin + 0.30
    low_v = v[v[:, 2] <= zmin + 0.30]
    if len(low_v) >= 2:
        bx = float(low_v[:, 0].max() - low_v[:, 0].min())
        by = float(low_v[:, 1].max() - low_v[:, 1].min())
    else:
        bx = by = 0.0
    min_span = min(bx, by)
    tip_ratio = h / max(min_span, 0.1)

    # >52-deg overhang % (nz < -0.788 above zmin + 0.30)
    oh_mask = (tm.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_52_pct = 100.0 * float(tm.area_faces[oh_mask].sum()) / max(float(tm.area_faces.sum()), 1e-6)

    return {
        "height_mm": round(h, 2),
        "z0_flat_area_mm2": round(z0_flat_area, 1),
        "base_span_mm": [round(bx, 2), round(by, 2)],
        "tip_ratio": round(tip_ratio, 3),
        "oh_52_pct": round(oh_52_pct, 2),
    }


def check_single_plate_shelf_pack(
    stl_paths: list[Path],
    plate_size_mm: float = 256.0,
    margin_mm: float = 12.0,
    gap_mm: float = 7.0,
) -> dict[str, Any]:
    """Verify all exported STLs shelf-pack cleanly onto ONE 256x256 mm build plate."""
    usable = plate_size_mm - 2.0 * margin_mm
    items = []
    for p in stl_paths:
        b = trimesh.load_mesh(str(p), force="mesh").bounds
        items.append((p.name, float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1])))

    # Sort descending by height (standard shelf heuristic)
    items_sorted = sorted(items, key=lambda x: -x[2])
    cur_x = 0.0
    cur_y = 0.0
    row_h = 0.0
    max_x = 0.0
    placements = []
    for name, w, h in items_sorted:
        if cur_x > 0.0 and (cur_x + w) > usable:
            cur_x = 0.0
            cur_y += row_h + gap_mm
            row_h = 0.0
        placements.append({"file": name, "x": round(cur_x, 2), "y": round(cur_y, 2), "w": round(w, 2), "h": round(h, 2)})
        cur_x += w + gap_mm
        max_x = max(max_x, cur_x - gap_mm)
        row_h = max(row_h, h)

    total_h = cur_y + row_h
    fits = (max_x <= usable) and (total_h <= usable)
    return {
        "plate_size_mm": plate_size_mm,
        "margin_mm": margin_mm,
        "gap_mm": gap_mm,
        "usable_mm": usable,
        "packed_aabb_mm": [round(max_x, 2), round(total_h, 2)],
        "fits_single_plate": bool(fits),
        "placements": placements,
    }


def write_model_listing_md(
    out_paths: list[Path],
    parts_audit: list[dict[str, Any]],
    pack_info: dict[str, Any],
) -> None:
    """Write a clear, warm, beginner-friendly MakerWorld Exclusive listing (`MODEL_LISTING.md`)."""
    total_grams = sum(p["est_pla_grams"] for p in parts_audit)
    listing = f"""# Hyperboloid Paradox Moiré Pen & Brush Studio Cup (Zero-Swap Bayonet Edition)

**A mesmerizing architectural pen, marker, and paintbrush cup that shimmers as you walk past — with ZERO AMS filament swaps, ZERO supports, and ZERO glue!**

---

## Why Makers Love This Upgrade

Most 3D-printed pen cups fall into two traps: plain ribbed cylinders that look generic, or thin open-mesh cups that string terribly, wobble, and snag delicate brush tips.

This 4-piece studio cup solves all of them at once:
- **Living Optical Moiré Shimmer (Zero Filament Swaps!):** 32 sweeping diamond-shaped lattice ribs twist in opposite directions in front of a contrasting 32-flute inner core. Because the two layers have an intentional air gap between them, simply walking past your desk triggers a crisp, hypnotic wave illusion — no electronics and no multi-color tower waste!
- **Two-Color Contrast on ANY Printer:** Print the outer cage and drip coaster in matte charcoal/black and the inner core in silk gold, copper, or vibrant matte teal on two quick plates (or all 4 pieces on one single 256×256 mm plate!). Every piece also fits comfortably on the **Bambu Lab A1 Mini (180×180 mm)**.
- **True Twist-Lock Assembly (No Glue Needed):** Both the outer lattice cage and the inner 4-section brush divider drop straight in and twist clockwise until they hit a built-in stop — so you can pick the cup up with one hand and pull out tight markers without the divider ever lifting out.
- **Built for Cosplay & Miniature Painters:** Four smooth curved cradles on the top rim hold wet paintbrushes horizontally without rolling, a center halo tube keeps tiny detail brushes standing straight and protected, and the removable sunburst drip coaster lifts right out for a 2-second sink rinse.

---

## Recommended Print Settings (Zero Supports!)

| Setting | Recommendation |
| :--- | :--- |
| **Layer Height** | `0.16 mm` (crispest lattice shimmer) or `0.20 mm` (fast standard) |
| **Wall Loops** | `3` walls |
| **Infill** | `15%` Gyroid |
| **Supports** | **OFF (0% Supports Required)** — every rib and twist-lock ramp prints cleanly on its own |
| **Brim** | None needed on a clean textured PEI plate |
| **Filament Estimate** | ~{total_grams:.0f} g total PLA (all 4 parts) |
| **Bed Compatibility** | All 4 parts fit on ONE `256 × 256 mm` plate ({pack_info['packed_aabb_mm'][0]:.0f} × {pack_info['packed_aabb_mm'][1]:.0f} mm); every individual part fits **A1 Mini (`180 × 180 mm`)** |

**Suggested Two-Color Combos:**
- **Obsidian & Silk Gold** *(Hero colorway)* — Matte Charcoal outer cage + coaster, Silk Gold inner core, Slate Grey divider
- **Arctic White & Matte Terracotta** — Bright studio desk vibe
- **Matte Forest Green & Silk Bronze** — Dark academia / miniature workbench

---

## What's Included (4 Ready-to-Print Parts)

| # | Part File | Everyday Name | Suggested Color | Print Orientation | Size (mm) | Est. PLA |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: |
| 1 | `MW248_01_Outer_CounterHelix_Lattice_Shell.stl` | Outer Twisted Lattice Cage | Matte Charcoal | Upright (flat base on bed) | {parts_audit[0]['dims_mm'][0]:.1f} × {parts_audit[0]['dims_mm'][1]:.1f} × {parts_audit[0]['dims_mm'][2]:.1f} | {parts_audit[0]['est_pla_grams']:.1f} g |
| 2 | `MW248_02_Inner_Moire_Core_DripBase.stl` | Inner Fluted Core & Weighted Base | Silk Gold | Upright (flat base on bed) | {parts_audit[1]['dims_mm'][0]:.1f} × {parts_audit[1]['dims_mm'][1]:.1f} × {parts_audit[1]['dims_mm'][2]:.1f} | {parts_audit[1]['est_pla_grams']:.1f} g |
| 3 | `MW248_03_TwistLock_4Quad_Brush_Divider.stl` | 4-Section Brush Divider & Center Tube | Slate Grey | **Upside-down** (wide ring flat on bed — pre-oriented!) | {parts_audit[2]['dims_mm'][0]:.1f} × {parts_audit[2]['dims_mm'][1]:.1f} × {parts_audit[2]['dims_mm'][2]:.1f} | {parts_audit[2]['est_pla_grams']:.1f} g |
| 4 | `MW248_04_Sunburst_Drip_Drain_Coaster.stl` | Sunburst Drip Coaster | Matte Charcoal | Upright (flat base on bed) | {parts_audit[3]['dims_mm'][0]:.1f} × {parts_audit[3]['dims_mm'][1]:.1f} × {parts_audit[3]['dims_mm'][2]:.1f} | {parts_audit[3]['est_pla_grams']:.1f} g |

---

## Easy 30-Second Assembly (No Glue!)

> **DO NOT GLUE** any of these pieces — every part twists or lifts out cleanly so you can swap colors or rinse out paint and pencil dust anytime!

1. **Lock the Outer Cage onto the Gold Base**
   - Hold the **Inner Fluted Core & Weighted Base** flat on your table.
   - Line up the 3 small tabs inside the bottom of the **Outer Twisted Lattice Cage** with the 3 open vertical slots near the bottom of the base, and **slide the cage straight down** until it rests on the base lip.
   - **Twist the outer cage clockwise** about 1/12 of a turn until it hits the built-in stop. Pick it up — it's locked together!

2. **Drop in the Sunburst Drip Coaster**
   - **Drop the Sunburst Drip Coaster** ribs-side-up straight down to the bottom of the cup.
   - Whenever you want to rinse out graphite dust or brush water, just pinch the two finger notches on opposite edges and lift it straight out!

3. **Twist-Lock the 4-Section Brush Divider**
   - Flip the **4-Section Brush Divider** right-side-up (wide flat collar ring on top).
   - Line up its 4 little side tabs with the 4 matching notches at the top rim of the inner core, **drop it straight down** until the collar seats, and **twist it clockwise** until it hits the stop.
   - Now you can yank out chunky markers without the divider ever pulling up — and rest wet brushes horizontally across the 4 curved notches on the top outer rim!

---

## Need Help or Want to Share Your Make?

Visit **`https://cosplaydad3d.web.app`** for builder support, and please upload a photo of your color combo in the MakerWorld comments!

**Tags:** `pen cup`, `brush holder`, `desk organizer`, `optical illusion`, `moire`, `hyperboloid`, `twisted vase`, `miniature painting`, `cosplay tools`, `no supports`, `no glue`, `two color`, `a1 mini`, `architectural`, `makerworld exclusive`
"""
    for p in out_paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(listing, encoding="utf-8")


# ===========================================================================
# Main Pipeline Execution & Mechanical QA Verification
# ===========================================================================
def main() -> None:
    t0 = time.perf_counter()
    model_root = qa.init_model_folders(SLUG)
    stl_dir = model_root / "05_Final_STL_Under500k"
    work_dir = model_root / "04_Blender_Working"
    qa_img_dir = model_root / "02_Paint_And_Finish_Concepts"
    tmf_dir = model_root / "06_Bambu_3MF_Profile"
    mw_ready_dir = model_root / "MakerWorld_Ready"

    print(f"\n{'=' * 78}")
    print(f"  {CODE} PROCEDURAL CAD & QA ENGINE: {CHOSEN_RIFF_TITLE}")
    print(f"{'=' * 78}")

    # 1. Build all 4 watertight manifold solids in print pose
    print("\n[1/6] Building 4 watertight 2-manifold parts...")
    m_shell_print = build_outer_lattice_shell()
    print(f"  - outer_lattice_shell:   {m_shell_print.num_tri():,} tris, vol={m_shell_print.volume()/1000:.2f} cm^3")

    m_core_print = build_inner_moire_core(work_dir)
    print(f"  - inner_moire_core_base: {m_core_print.num_tri():,} tris, vol={m_core_print.volume()/1000:.2f} cm^3")

    m_div_print = build_twist_brush_divider()
    print(f"  - twist_brush_divider:   {m_div_print.num_tri():,} tris, vol={m_div_print.volume()/1000:.2f} cm^3")

    m_coaster_print = build_sunburst_drip_coaster()
    print(f"  - sunburst_drip_coaster: {m_coaster_print.num_tri():,} tris, vol={m_coaster_print.volume()/1000:.2f} cm^3")

    # 2. Export binary STLs & run comprehensive geometric + build-plate QA gate
    print("\n[2/6] Exporting STLs and running manifold + build-plate QA audits...")
    part_specs = [
        ("outer_lattice_shell", "MW248_01_Outer_CounterHelix_Lattice_Shell.stl", m_shell_print, (36, 40, 48)),
        ("inner_moire_core_base", "MW248_02_Inner_Moire_Core_DripBase.stl", m_core_print, (218, 172, 74)),
        ("twist_brush_divider", "MW248_03_TwistLock_4Quad_Brush_Divider.stl", m_div_print, (76, 84, 96)),
        ("sunburst_drip_coaster", "MW248_04_Sunburst_Drip_Drain_Coaster.stl", m_coaster_print, (36, 40, 48)),
    ]

    stl_paths: list[Path] = []
    parts_audit: list[dict[str, Any]] = []
    all_parts_passed = True

    for part_id, fname, m_solid, rgb in part_specs:
        stl_path = stl_dir / fname
        qa.write_binary_stl(m_solid, stl_path, header_text=f"CosplayDad3D {CODE} {part_id}")
        stl_paths.append(stl_path)

        rep = qa.audit_part_stl(
            stl_path,
            expected_islands=1,
            min_tris=1800,
            max_tris=480000,
            min_unique_normals=180,
            min_bed_area_mm2=40.0,
        )
        plate_m = compute_plate_printability_metrics(stl_path)
        rep["part_id"] = part_id
        rep["ams_color_rgb"] = list(rgb)
        rep.update(plate_m)

        # Enforce strict build-plate rules matching audit_3mf_build_plate.py
        if rep["steep_overhang_pct"] >= 6.0:
            rep["errors"].append(f"Steep overhang {rep['steep_overhang_pct']:.2f}% >= 6.0%")
        if rep["oh_52_pct"] > 12.0:
            rep["errors"].append(f">52-deg overhang {rep['oh_52_pct']:.2f}% > 12.0%")
        if rep["height_mm"] > 12.0 and rep["tip_ratio"] > 4.0:
            rep["errors"].append(f"Tip-over ratio {rep['tip_ratio']:.2f} > 4.0")
        if rep["z0_flat_area_mm2"] < 40.0:
            rep["errors"].append(f"Z0 flat PEI contact {rep['z0_flat_area_mm2']:.1f} mm^2 < 40.0")
        rep["passed"] = len(rep["errors"]) == 0
        all_parts_passed = all_parts_passed and rep["passed"]
        parts_audit.append(rep)

        status = "PASS" if rep["passed"] else "FAIL"
        print(
            f"  [{status}] {fname:45s} | tris={rep['triangles']:6,d} | isl={rep['islands']} | "
            f"Z0={rep['z0_flat_area_mm2']:6.1f}mm2 | tip={rep['tip_ratio']:.2f} | "
            f"oh55={rep['steep_overhang_pct']:.2f}% oh52={rep['oh_52_pct']:.2f}% | "
            f"norms={rep['unique_normals']}"
        )
        for err in rep["errors"]:
            print(f"         ERROR: {err}")

    # 3. Single-plate shelf-packing check (256x256 mm, margin=12, gap=7)
    print("\n[3/6] Checking single-plate shelf packing (256x256 mm) & packaging .3mf...")
    pack_7 = check_single_plate_shelf_pack(stl_paths, plate_size_mm=256.0, margin_mm=12.0, gap_mm=7.0)
    pack_10 = check_single_plate_shelf_pack(stl_paths, plate_size_mm=256.0, margin_mm=12.0, gap_mm=10.0)
    single_plate_ok = pack_7["fits_single_plate"] and pack_10["fits_single_plate"]
    print(
        f"  - Shelf pack (gap=7mm):  {pack_7['packed_aabb_mm'][0]:.1f} x {pack_7['packed_aabb_mm'][1]:.1f} mm "
        f"(usable {pack_7['usable_mm']:.0f}x{pack_7['usable_mm']:.0f}) -> {'PASS' if pack_7['fits_single_plate'] else 'FAIL'}"
    )
    print(
        f"  - Shelf pack (gap=10mm): {pack_10['packed_aabb_mm'][0]:.1f} x {pack_10['packed_aabb_mm'][1]:.1f} mm "
        f"(usable {pack_10['usable_mm']:.0f}x{pack_10['usable_mm']:.0f}) -> {'PASS' if pack_10['fits_single_plate'] else 'FAIL'}"
    )

    out_3mf = tmf_dir / f"{SLUG}_Plate.3mf"
    qa.package_multiobject_3mf(
        stl_paths,
        out_3mf,
        title=f"{CODE} {CHOSEN_RIFF_TITLE}",
        native_bambu=False,
    )
    print(f"  - Packaged multi-object 3MF: {out_3mf.name} ({out_3mf.stat().st_size / 1024:.1f} KB)")

    # 4. Assemble exact 3D poses & run all 7 mechanical clearance & collision checks
    print("\n[4/6] Running 7 assembled & drop-in pose mechanical clearance audits...")
    m_core_asm = m_core_print  # Grounded at Z_asm = 0.00..110.20 mm
    m_shell_entry = m_shell_print.translate([0.0, 0.0, Z_SHELL_OFFSET])
    m_shell_locked = m_shell_entry.rotate([0.0, 0.0, -LOWER_TWIST_LOCK_DEG])  # -30 deg CW -> lugs at 0/120/240
    m_div_entry = m_div_print.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, Z_DIV_ASM_TOP])
    m_div_locked = m_div_entry.rotate([0.0, 0.0, -UPPER_TWIST_LOCK_DEG])     # -22.5 deg CW -> ears/blades at 0/90/180/270
    m_coaster_asm = m_coaster_print.translate([0.0, 0.0, Z_COASTER_OFFSET])

    clearance_checks = [
        (
            m_shell_locked,
            m_core_asm,
            "outer_lattice_shell (locked CW -30 deg)",
            "inner_moire_core_base",
            0.22,
            0.40,
        ),
        (
            m_shell_entry,
            m_core_asm,
            "outer_lattice_shell (drop-in entry 0 deg)",
            "inner_moire_core_base",
            0.22,
            0.40,
        ),
        (
            m_core_asm,
            m_div_locked,
            "inner_moire_core_base",
            "twist_brush_divider (locked CW -22.5 deg)",
            0.22,
            0.40,
        ),
        (
            m_core_asm,
            m_div_entry,
            "inner_moire_core_base",
            "twist_brush_divider (drop-in entry 0 deg)",
            0.22,
            0.40,
        ),
        (
            m_core_asm,
            m_coaster_asm,
            "inner_moire_core_base",
            "sunburst_drip_coaster (seated)",
            0.22,
            0.40,
        ),
        (
            m_div_locked,
            m_coaster_asm,
            "twist_brush_divider (locked)",
            "sunburst_drip_coaster (seated)",
            0.24,
            0.48,
        ),
        (
            m_shell_locked,
            m_div_locked,
            "outer_lattice_shell (locked)",
            "twist_brush_divider (non-mating coaxial)",
            1.20,
            2.00,
        ),
    ]

    clearance_audit: list[dict[str, Any]] = []
    all_clearances_passed = True
    mating_min_clearances: list[float] = []

    for ma, mb, la, lb, lo, hi in clearance_checks:
        c_rep = qa.audit_pair_clearance(ma, mb, la, lb, min_gap_mm=lo, max_gap_mm=hi)
        # Also confirm strict zero intersection volume
        if c_rep["intersection_volume_mm3"] > 0.0:
            c_rep["passed"] = False
            c_rep["errors"].append(f"Non-zero intersection volume {c_rep['intersection_volume_mm3']} mm^3")
        all_clearances_passed = all_clearances_passed and c_rep["passed"]
        clearance_audit.append(c_rep)
        if lo < 1.0:
            mating_min_clearances.append(float(c_rep["min_clearance_mm"]))
        st = "PASS" if c_rep["passed"] else "FAIL"
        print(
            f"  [{st}] {c_rep['pair']:68s} | overlap={c_rep['intersection_volume_mm3']:.5f} mm3 | "
            f"min_clr={c_rep['min_clearance_mm']:.3f} mm (target {lo:.2f}..{hi:.2f})"
        )
        for err in c_rep["errors"]:
            print(f"         ERROR: {err}")

    # 4b. Continuous Full-Trajectory Kinematic Assembly Sweep & Positive Retention Verification
    #     Proves ZERO "ship-in-a-bottle" collisions along EVERY drop-in & twist trajectory, AND
    #     proves positive mechanical interlock when pulling upward on both locked bayonets!
    print("\n[4b/6] Running continuous kinematic drop-in, twist-sweep, and axial lock-retention audits...")
    kinematic_checks: list[dict[str, Any]] = []

    def _run_sweep(name: str, samples: list[tuple[str, float]]) -> dict[str, Any]:
        max_ov = max(ov for _, ov in samples)
        worst_lbl = max(samples, key=lambda x: x[1])[0]
        ok = max_ov == 0.0
        rec = {
            "sweep": name,
            "poses_tested": len(samples),
            "max_overlap_mm3": round(max_ov, 5),
            "worst_pose": worst_lbl,
            "passed": ok,
        }
        kinematic_checks.append(rec)
        print(f"  [{'PASS' if ok else 'FAIL'}] {name:52s} | poses={len(samples):2d} | max_overlap={max_ov:.5f} mm^3")
        return rec

    _run_sweep(
        "Outer shell vertical drop-in (dz = 0..+120 mm)",
        [(f"dz=+{dz:.1f}mm", float((m_shell_entry.translate([0.0, 0.0, float(dz)]) ^ m_core_asm).volume())) for dz in np.linspace(0.0, 120.0, 49)],
    )
    _run_sweep(
        "Outer shell CW twist-lock (0..-30 deg)",
        [(f"ang={ang:.1f}deg", float((m_shell_entry.rotate([0.0, 0.0, float(ang)]) ^ m_core_asm).volume())) for ang in np.linspace(0.0, -LOWER_TWIST_LOCK_DEG, 16)],
    )
    _run_sweep(
        "Divider vertical drop-in (dz = 0..+115 mm)",
        [(f"dz=+{dz:.1f}mm", float((m_div_entry.translate([0.0, 0.0, float(dz)]) ^ m_core_asm).volume())) for dz in np.linspace(0.0, 115.0, 47)],
    )
    _run_sweep(
        "Divider CW twist-lock (0..-22.5 deg)",
        [(f"ang={ang:.1f}deg", float((m_div_entry.rotate([0.0, 0.0, float(ang)]) ^ m_core_asm).volume())) for ang in np.linspace(0.0, -UPPER_TWIST_LOCK_DEG, 16)],
    )
    _run_sweep(
        "Sunburst coaster vertical drop-in (dz = 0..+115 mm)",
        [(f"dz=+{dz:.1f}mm", float((m_coaster_asm.translate([0.0, 0.0, float(dz)]) ^ m_core_asm).volume())) for dz in np.linspace(0.0, 115.0, 47)],
    )

    # Positive mechanical retention proof (pulling locked parts UP by +1.5 mm MUST engage the bayonet hood!)
    lower_lock_engage_mm3 = float((m_shell_locked.translate([0.0, 0.0, 1.5]) ^ m_core_asm).volume())
    upper_lock_engage_mm3 = float((m_div_locked.translate([0.0, 0.0, 1.5]) ^ m_core_asm).volume())
    lower_retention_ok = lower_lock_engage_mm3 > 50.0
    upper_retention_ok = upper_lock_engage_mm3 > 30.0
    print(
        f"  [{'PASS' if lower_retention_ok else 'FAIL'}] Lower 3-lug bayonet pullout retention (+1.5mm pull): "
        f"hood_engage={lower_lock_engage_mm3:.1f} mm^3 (> 50 mm^3)"
    )
    print(
        f"  [{'PASS' if upper_retention_ok else 'FAIL'}] Upper 4-ear divider pullout retention (+1.5mm pull): "
        f"hood_engage={upper_lock_engage_mm3:.1f} mm^3 (> 30 mm^3)"
    )
    all_kinematics_passed = (
        all(r["passed"] for r in kinematic_checks) and lower_retention_ok and upper_retention_ok
    )

    # Verify analytical wet-brush saddle floor Z clearance above divider top collar
    saddle_floor_z_asm = Z_SHELL_OFFSET + H_SHELL - SADDLE_DEPTH_MM
    div_top_z_asm = float(m_div_locked.bounding_box()[5])
    saddle_vertical_gap = round(saddle_floor_z_asm - div_top_z_asm, 3)
    saddle_gap_ok = saddle_vertical_gap >= 0.50
    print(
        f"  [{'PASS' if saddle_gap_ok else 'FAIL'}] Wet-brush saddle floor (Z={saddle_floor_z_asm:.2f}) "
        f"above divider top (Z={div_top_z_asm:.2f}): gap={saddle_vertical_gap:.3f} mm (>= 0.50 mm)"
    )

    all_passed = bool(
        all_parts_passed
        and all_clearances_passed
        and all_kinematics_passed
        and single_plate_ok
        and saddle_gap_ok
    )
    global_min_clr = round(min(mating_min_clearances), 3) if mating_min_clearances else 0.0

    # 5. Render 4-panel Studio + Internal Mechanism Cutaway verification sheet (Y = 0.0 slices
    #    right through locked lower bayonet lug #0, locked upper divider ears #0/#2, coaxial journal,
    #    optical parallax moire gap, sunburst drip coaster, and debossed Maker's Mark!)
    print("\n[5/6] Rendering 1600x1200 4-panel Studio + Internal Cutaway QA Sheet...")
    assembled_vis_parts = [
        (m_shell_locked, (38, 43, 52), "01 Outer Lattice Cage"),
        (m_core_asm, (220, 174, 72), "02 Inner Moire Core"),
        (m_div_locked, (82, 92, 108), "03 Twist-Lock Divider"),
        (m_coaster_asm, (48, 56, 68), "04 Sunburst Coaster"),
    ]
    total_tris = sum(p["triangles"] for p in parts_audit)
    max_oh52 = max(p["oh_52_pct"] for p in parts_audit)
    metrics_lines = [
        (
            f"QA STATUS: {'ALL PASSED (0 COLLISIONS)' if all_passed else 'FAILED'}  |  "
            f"Parts: 4 Watertight 1-Island STLs ({total_tris:,} tris)  |  "
            f"Envelope: Ø94.0 x {H_ASSEMBLED:.1f} mm  |  Plate Pack: {pack_7['packed_aabb_mm'][0]:.0f}x{pack_7['packed_aabb_mm'][1]:.0f} mm"
        ),
        (
            f"CLEARANCES: Min Mating Gap = {global_min_clr:.3f} mm (7/7 static + 175-pose kinematic sweep = 0.000 mm^3)  |  "
            f"Optical Air-Gap: 2.80-6.00 mm  |  Saddle Gap: {saddle_vertical_gap:.2f} mm"
        ),
        (
            f"FDM PRINTABILITY: 0% Supports (Max >52-deg OH = {max_oh52:.2f}%)  |  "
            f"Max Tip Ratio = {max(p['tip_ratio'] for p in parts_audit):.2f} (<=4.0)  |  "
            f"Min Bed Area = {min(p['z0_flat_area_mm2'] for p in parts_audit):.0f} mm^2  |  Zero AMS Swaps"
        ),
    ]
    qa_sheet_path = qa_img_dir / f"{CODE}_QA_Quad_Sheet.png"
    qa.render_quad_verification_sheet(
        assembled_vis_parts,
        qa_sheet_path,
        title=f"{CODE} — HYPERBOLOID PARADOX MOIRÉ COUNTER-HELIX STUDIO CUP",
        subtitle="4-Part Zero-Swap Bayonet Assembly  |  32-Rib Hyperboloid Lattice + 32-Flute Contrast Core + Twist Divider + Drip Coaster",
        metrics_lines=metrics_lines,
        cut_axis="y",
        cut_offset=0.0,
    )
    shutil.copy2(qa_sheet_path, mw_ready_dir / qa_sheet_path.name)
    print(f"  - Saved QA sheet: {qa_sheet_path}")

    # 6. Save QA_REPORT.json and MODEL_LISTING.md
    print("\n[6/6] Writing QA_REPORT.json and MODEL_LISTING.md...")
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
        "kinematic_sweep_audit": kinematic_checks,
        "axial_lock_retention_mm3": {
            "lower_3lug_bayonet_1_5mm_pull": round(lower_lock_engage_mm3, 2),
            "upper_4ear_divider_1_5mm_pull": round(upper_lock_engage_mm3, 2),
            "passed": bool(lower_retention_ok and upper_retention_ok),
        },
        "wet_brush_saddle_vertical_gap_mm": saddle_vertical_gap,
        "single_plate_pack": {
            "gap_7mm": pack_7,
            "gap_10mm": pack_10,
            "fits_single_256_plate": single_plate_ok,
        },
        "min_mating_clearance_mm": global_min_clr,
        "all_passed": all_passed,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    report_path = model_root / "QA_REPORT.json"
    report_path.write_text(json.dumps(qa_report, indent=2), encoding="utf-8")

    write_model_listing_md(
        [model_root / "MODEL_LISTING.md", mw_ready_dir / "MODEL_LISTING.md"],
        parts_audit,
        pack_7,
    )

    elapsed = time.perf_counter() - t0
    print(f"\n{'=' * 78}")
    print(
        f"  {CODE} COMPLETE in {elapsed:.1f}s | all_passed={all_passed} | "
        f"stls={len(stl_paths)} | min_mating_clearance={global_min_clr:.3f} mm"
    )
    print(f"{'=' * 78}\n")

    if not all_passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
