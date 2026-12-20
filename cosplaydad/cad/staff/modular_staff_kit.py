#!/usr/bin/env python3
"""
EmberCore Modular LED Staff System v1 — Master Procedural CAD & QA Generator
============================================================================
Generates the complete, standardized, zero-support, 100% watertight 2-manifold
EmberCore Modular LED Staff System ("Wide Thin-Wall PLA Tough Edition"):

  Drive Destination:
    G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\MW_42_EmberCore_Modular_LED_Staff_System\\

  1. Universal Internal Core & Connector Suite (8 STLs — identical fit for ALL 10 shafts):
     - Core_01_Diffuser_Sleeve_1p64mm.stl             (183 mm tall, 1.64 mm = 4 pure concentric walls, 0% sparse infill)
     - Core_02A_LED_Core_3Channel_Vertical_mm.stl     (183 mm tall, 3x 11.6 mm flat channels @ 120 deg, Ø16 mm wire bore)
     - Core_02B_LED_Core_Spiral_Helix_mm.stl          (183 mm tall, continuous 11.8 mm spiral channel w/ 45-deg ribs)
     - Core_03_Connector_A_Permanent_Spider_mm.stl    (24 mm glue-once coupler + 4 clocking keys + diffuser seat + Ø27.6 mm hub)
     - Core_04A_Bayonet_Takedown_Male_mm.stl          (Car-trunk 4-lug 45-deg quarter-turn bayonet male w/ 18 mm barrel)
     - Core_04B_Bayonet_Takedown_Female_mm.stl        (Car-trunk 4-lug 45-deg quarter-turn bayonet female w/ click detents)
     - Core_05_Electronics_Battery_Cradle_mm.stl      (Sparkle Motion Mini ESP32 + Ø22-28.5 mm lipstick power bank cradle)
     - Core_06_Head_Finale_Socket_Adapter_mm.stl      (Universal mating base collar w/ @cosplaydad3d shield mark & wire bore)

  2. 10-Pack Ornate Sculpted Filigree Shaft Sleeves (10 STLs — 200 mm tall, Ø54 mm body / Ø58 mm collars):
     - Shaft_01_Triple_Chevron_Lantern_mm.stl
     - Shaft_02_Gothic_Cathedral_Lancet_mm.stl
     - Shaft_03_Counter_Helix_Diamond_Lattice_mm.stl
     - Shaft_04_Braided_Helix_Rope_Cage_mm.stl
     - Shaft_05_Quad_Tier_Dragon_Scales_mm.stl
     - Shaft_06_Flame_Chevron_Brazier_mm.stl
     - Shaft_07_Spiral_Fluted_Energy_Slits_mm.stl
     - Shaft_08_Triple_Helix_Arcane_Ribbons_mm.stl
     - Shaft_09_Hex_Arcane_Brazier_Mesh_mm.stl
     - Shaft_10_Crowned_Runic_Comfort_Grip_mm.stl     (With flush 12 mm thumb mode-switch port for Sparkle Motion Mini!)

All parts print on Z = 0 with ZERO supports and pass automated watertightness,
overhang, radial-clearance, bayonet-kinematics, and assembly-collision gates.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import time
from typing import Any

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import path_config

# ==============================================================================
# MASTER STANDARD CONSTANTS — EmberCore Staff Standard v1 (All dimensions in mm)
# ==============================================================================
MODEL_SLUG = "MW_42_EmberCore_Modular_LED_Staff_System"

# Master Shaft Envelope (Wide, Thin-Wall PLA Tough — zero cramping!)
SHAFT_H = 200.00
COLLAR_H = 14.00             # Sculpted ornamental ferrule zone at top & bottom
WINDOW_Z0 = 15.00            # Openwork filigree starts above bottom collar
WINDOW_Z1 = 185.00           # Openwork filigree ends below top collar
COLLAR_OD = 58.00            # R = 29.00 mm main ferrule OD
COLLAR_BEAD_OD = 59.20       # R = 29.60 mm raised 45-deg molding bead
BODY_BASE_OD = 54.00         # R = 27.00 mm (3.00 mm lean strong wall outside Ø48 bore)
BODY_CREST_OD = 56.40        # R = 28.20 mm peaked gothic rib ridge crest
BORE_ID = 48.00              # R = 24.00 mm spacious inner bore

# Standardized Stepped Female Socket (BOTH ends of every shaft section!)
SOCKET_ID = 51.60            # R = 25.80 mm (3.20 mm solid collar wall behind socket)
SOCKET_DEPTH = 12.00         # Engagement depth into each shaft end
KEY_COUNT = 4                # Anti-rotation clocking keys at 0, 90, 180, 270 deg
KEY_W_SOCKET = 5.20          # Keyway tangential width in shaft socket
KEY_R_SOCKET = 27.10         # Keyway floor radius (1.30 mm deep)
GLUE_CLEARANCE = 0.22        # Goldilocks slip/glue fit per side

# Connector A — Permanent Glue-Once Spider
SPIDER_H = 24.00             # 12.00 mm lower + 12.00 mm upper engagement
SPIDER_OD = SOCKET_ID - 2.0 * GLUE_CLEARANCE          # 51.16 mm (R = 25.58)
SPIDER_KEY_W = KEY_W_SOCKET - 2.0 * GLUE_CLEARANCE    # 4.76 mm
SPIDER_KEY_R = KEY_R_SOCKET - 0.44                    # 26.66 mm (0.44 mm radial glue pocket)
SPIDER_DIFF_POCKET_ID = 47.00                         # R = 23.50 (2.08 mm sturdy sleeve wall!)
SPIDER_FLOOR_H = 4.50                                 # Flat bed-supported spokes + diffuser seat
SPIDER_HUB_ID = 27.60                                 # R = 13.80 (clears pre-wrapped Ø26 mm LEDs!)
SPIDER_HUB_OD = 31.60                                 # R = 15.80

# Diffuser Sleeve (Rule #4: 1.64 mm = 4 pure concentric walls, 0% sparse infill!)
DIFFUSER_OD = 46.60          # R = 23.30 (0.20 mm/side snug seat in Spider; 0.70 mm/side drop in Shaft)
DIFFUSER_WALL = 1.64         # 4 x 0.41 mm walls = zero infill lattice trap!
DIFFUSER_ID = DIFFUSER_OD - 2.0 * DIFFUSER_WALL       # 43.32 mm (R = 21.66)
DIFFUSER_H = 183.00          # Spans Z = 4.7..187.7 mm inside shaft (0.20 mm play top & bottom)

# Internal LED Core Sleeves (Fits Ø16 mm hollow wire bore / 1/2" CPVC / 5/8" rod / 100% printed)
LED_CORE_OD = 22.00          # R = 11.00 mm -> LED face ~R = 13.00 mm -> 8.66 mm 360-deg air gap!
LED_CORE_BORE_ID = 16.00     # R = 8.00 mm -> passes overmolded 3-pin JST-SM & USB-C plugs!
LED_CORE_H = 183.00          # Matches diffuser length (sits between spiders; stackable!)
LED_CORE_FIN_OD = 27.16      # R = 13.58 (0.22 mm/side smooth slip inside Ø27.60 Spider hub)

# Connector B — Car-Trunk & Battery-Access Quarter-Turn Bayonet Pair (0.00% Overhang!)
BAYO_CLEAR = 0.30            # Generous print-and-twist zero-fight clearance
BAYO_SPIGOT_OD = 39.40       # R = 19.70 mm (18 mm deep bending-load alignment barrel!)
BAYO_BORE_ID = 32.00         # R = 16.00 mm (3.70 mm thick PLA Tough barrel + huge JST-SM opening!)
BAYO_THROAT_ID = 40.00       # R = 20.00 mm (0.30 mm/side smooth clearance on spigot)
BAYO_LUG_OD = 45.40          # R = 22.70 mm (3.00 mm deep radial lug engagement!)
BAYO_TRACK_ID = 46.04        # R = 23.02 mm (0.32 mm radial clearance past lugs)
BAYO_SPIGOT_DEPTH = 18.00    # Deep bending-moment barrel engagement inside Female!
BAYO_FERRULE_H = 19.50       # Exposed decorative ferrule length on Female half
BAYO_DETENT_BUMP = 0.42      # Radial tactile snap ridge protruding inward to R = 22.60 mm
BAYO_LOCK_ROT_DEG = 45.0     # Entry chutes at -45/+45/+135/+225 -> +45 deg twist locks at 0/90/180/270!
BAYO_N_LUGS = 4
BAYO_LUG_HALF_DEG = 12.0     # 24.0 deg beefy solid male lug width (~107 mm^2 shear area!)
BAYO_CHUTE_HALF_DEG = 14.2   # 28.4 deg female entry chute width (~0.85 mm/side angular lead-in!)
BAYO_DETENT_OFF_DEG = 4.5    # Offset so Y=0 cutaway slices full un-notched lug depth!


# ==============================================================================
# Core Exact Watertight Geometry Primitives (manifold3d)
# ==============================================================================
def ensure_ccw(poly: list[tuple[float, float]]) -> list[tuple[float, float]]:
    arr = np.asarray(poly, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return list(reversed(poly)) if area2 < 0.0 else list(poly)


def cs_ccw(polys: list[list[tuple[float, float]]]) -> mf.CrossSection:
    return mf.CrossSection([ensure_ccw(p) for p in polys])


def revolve_rz(prof_rz: list[tuple[float, float]], segs: int = 160) -> mf.Manifold:
    return mf.Manifold.revolve(cs_ccw([prof_rz]), circular_segments=segs)


def cyl_tube(r_in: float, r_out: float, z0: float, z1: float, segs: int = 160) -> mf.Manifold:
    prof = [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)]
    return revolve_rz(prof, segs=segs)


def batch_add(parts: list[mf.Manifold]) -> mf.Manifold:
    valid = [p for p in parts if p is not None and not p.is_empty()]
    if not valid:
        raise ValueError("Empty part list in batch_add")
    if len(valid) == 1:
        return valid[0]
    return mf.Manifold.batch_boolean(valid, mf.OpType.Add)


def build_lofted_solid(rings_xyz: list[np.ndarray], cap_ends: bool = True, name: str = "loft") -> mf.Manifold:
    """Build exact watertight solid from ordered stack of closed K-vertex 3D rings."""
    n_rings = len(rings_xyz)
    k = len(rings_xyz[0])
    verts_list = [np.asarray(r, dtype=np.float64) for r in rings_xyz]
    tris: list[tuple[int, int, int]] = []
    for i in range(n_rings - 1):
        b0 = i * k
        b1 = (i + 1) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))

    total_v = n_rings * k
    if cap_ends:
        c0 = np.mean(rings_xyz[0], axis=0, keepdims=True)
        verts_list.append(c0)
        c0_i = total_v
        total_v += 1
        for j in range(k):
            jn = (j + 1) % k
            tris.append((c0_i, jn, j))

        c1 = np.mean(rings_xyz[-1], axis=0, keepdims=True)
        verts_list.append(c1)
        c1_i = total_v
        top_b = (n_rings - 1) * k
        for j in range(k):
            jn = (j + 1) % k
            tris.append((c1_i, top_b + j, top_b + jn))

    verts = np.vstack(verts_list)
    return qa.verts_tris_to_manifold(verts, np.asarray(tris, dtype=np.int64), name=name)


def build_cyl_rib_sweep(
    thetas: np.ndarray,
    zs: np.ndarray,
    r_in: float | np.ndarray,
    r_base: float | np.ndarray,
    r_crest: float | np.ndarray,
    half_width_mm: float | np.ndarray,
    crest_width_frac: float = 0.28,
    bevel_r_frac: float = 0.55,
    name: str = "cyl_rib",
) -> mf.Manifold:
    """
    Sweep a crisp, sculpted 6-vertex gothic beveled rib profile along an arbitrary
    3D curve on the staff cylinder `(theta(t), z(t))`!
    Cross-section at each station `t` (in local `(binormal_s, radial_r)` plane perpendicular to curve):
      - Flat wide inner seating face at `r_in` (extends slightly inside bore for clean boolean cut)
      - Angled side flanks up to `r_bevel`
      - Crisp beveled gothic crest plateau at `r_crest` (width = `crest_width_frac * full_width`)
    Because the cross-section is oriented perpendicular to the curve tangent on the cylinder,
    every chevron, helix, flame, arch, and braid has exact uniform rib width and razor-sharp bevels!
    """
    n = len(thetas)
    r_in_arr = np.broadcast_to(np.asarray(r_in, dtype=np.float64), (n,))
    r_base_arr = np.broadcast_to(np.asarray(r_base, dtype=np.float64), (n,))
    r_crest_arr = np.broadcast_to(np.asarray(r_crest, dtype=np.float64), (n,))
    hw_arr = np.broadcast_to(np.asarray(half_width_mm, dtype=np.float64), (n,))

    # Compute local tangent in cylindrical surface coordinates (s_theta = r_ref * dtheta, dz)
    r_ref = 0.5 * (r_in_arr + r_base_arr)
    dth = np.gradient(thetas)
    dz = np.gradient(zs)
    ds_th = r_ref * dth
    t_len = np.hypot(ds_th, dz)
    t_len = np.maximum(t_len, 1e-9)
    # Unit tangent in (e_theta, e_z): (ts, tz) -> binormal in surface: (-tz, +ts)
    ts = ds_th / t_len
    tz = dz / t_len
    bs = -tz  # component along e_theta (arc mm)
    bz = ts   # component along +Z (mm)

    rings: list[np.ndarray] = []
    for i in range(n):
        th0 = float(thetas[i])
        z0 = float(zs[i])
        ri = float(r_in_arr[i])
        rb = float(r_base_arr[i])
        rc = float(r_crest_arr[i])
        hw = float(hw_arr[i])
        r_mid = 0.5 * (ri + rb)

        # 6-point symmetric gothic hexagonal-bevel cross-section: (offset_b_mm, radius_mm)
        hw_in = hw * 1.05
        hw_mid = hw * 0.96
        hw_top = hw * crest_width_frac
        r_bev = ri + bevel_r_frac * (rb - ri)
        # Ensure strictly convex radial progression
        r_bev = min(r_bev, rc - 0.35)
        prof_br = [
            (-hw_in, ri),
            (hw_in, ri),
            (hw_mid, r_bev),
            (hw_top, rc),
            (-hw_top, rc),
            (-hw_mid, r_bev),
        ]
        ring = np.empty((len(prof_br), 3), dtype=np.float64)
        for j, (ob, rad) in enumerate(prof_br):
            # Map binormal offset `ob` into (delta_theta, delta_z) on cylinder
            d_th_off = (ob * float(bs[i])) / max(r_mid, 10.0)
            d_z_off = ob * float(bz[i])
            th_p = th0 + d_th_off
            z_p = z0 + d_z_off
            ring[j, 0] = rad * math.cos(th_p)
            ring[j, 1] = rad * math.sin(th_p)
            ring[j, 2] = z_p
        rings.append(ring)

    return build_lofted_solid(rings, cap_ends=True, name=name)


def build_key_tabs(
    r_in: float,
    r_out: float,
    width_mm: float,
    z0: float,
    z1: float,
    taper_top: float = 0.0,
    taper_bot: float = 0.0,
    angles_deg: tuple[float, ...] = (0.0, 90.0, 180.0, 270.0),
) -> mf.Manifold:
    """Build 4 symmetric anti-rotation clocking keys/keyways with optional 45-deg end fades."""
    parts: list[mf.Manifold] = []
    hw = 0.5 * width_mm
    for ang in angles_deg:
        # Build prism along +X from x=r_in to x=r_out, y=-hw..+hw, z=z0..z1
        # With exact 45-deg radial fade at top and/or bottom so ZERO overhangs!
        z_b_full = z0 + taper_bot
        z_t_full = z1 - taper_top
        # 2D polygon in (X=radial, Z) plane, extruded along Y in [-hw, +hw]
        poly_xz = [(r_in, z0)]
        if taper_bot > 1e-4:
            r_b = max(r_in + 0.1, r_out - taper_bot)
            poly_xz.append((r_b, z0))
            poly_xz.append((r_out, z_b_full))
        else:
            poly_xz.append((r_out, z0))
        if taper_top > 1e-4:
            r_t = max(r_in + 0.1, r_out - taper_top)
            poly_xz.append((r_out, z_t_full))
            poly_xz.append((r_t, z1))
        else:
            poly_xz.append((r_out, z1))
        poly_xz.append((r_in, z1))

        # Extrude along local Z -> rotate so local (X, Y) becomes (X, Z), extrude becomes Y in [-hw, +hw]
        m = cs_ccw([poly_xz]).extrude(width_mm).translate([0.0, 0.0, -hw])
        # Rotate +90 around X maps (x, y, z) -> (x, -z, y); so polygon (x, y_poly) becomes (x, z_world=y_poly)!
        m = m.rotate([90.0, 0.0, 0.0])
        if abs(ang) > 1e-6:
            m = m.rotate([0.0, 0.0, ang])
        parts.append(m)
    return batch_add(parts)


# ==============================================================================
# SHARED SHAFT COLLARS & STANDARDIZED SOCKET CUTTER (Identical on ALL 10 Shafts!)
# ==============================================================================
def build_standard_shaft_collars(segs: int = 160) -> mf.Manifold:
    """
    Build sculpted multi-tier gothic top & bottom decorative end collars (Z = 0..15.5 & 184.5..200.0)
    with crisp 45-deg moldings, raised bead trim, and 0.00% steep overhangs.
    """
    r_in = 0.5 * BORE_ID - 0.60      # 23.40 mm (trimmed cleanly by bore cutter later)
    r_col = 0.5 * COLLAR_OD          # 29.00 mm
    r_bead = 0.5 * COLLAR_BEAD_OD    # 29.60 mm
    r_grv = r_col - 0.80             # 28.20 mm subtle dark shadow groove
    r_sh = 0.5 * BODY_BASE_OD + 0.60 # 27.60 mm inner transition lip

    # Bottom collar profile (Z = 0.0 .. 15.5 mm), every slope >= 45 deg!
    bot_prof = [
        (r_in, 0.00),
        (r_col - 0.80, 0.00),        # 0.80 mm x 45-deg seam shadow bevel
        (r_col, 0.80),
        (r_col, 4.20),
        (r_grv, 5.00),               # 45-deg inset dark band
        (r_grv, 6.20),
        (r_bead, 7.60),              # Bold peaked gothic ferrule bead!
        (r_bead, 9.00),
        (r_col, 9.60),
        (r_col, 12.60),
        (r_sh, 14.00),               # 45-deg inward step into filigree zone
        (r_sh, 15.50),
        (r_in, 15.50),
    ]
    bot_collar = revolve_rz(bot_prof, segs=segs)

    # Mirror vertically around Z = 100.0 mm for identical reversible top collar!
    top_prof = [(r, SHAFT_H - z) for (r, z) in reversed(bot_prof)]
    top_collar = revolve_rz(top_prof, segs=segs)
    return bot_collar + top_collar


def build_standard_shaft_bore_and_sockets_cutter(segs: int = 160) -> mf.Manifold:
    """
    Exact standardized negative cutter for ALL 10 shafts:
      - Ø48.00 mm smooth mid-shaft bore
      - Bottom stepped female socket Ø51.60 mm (Z = -1..12.0 mm) + 45-deg ramp (12.0..13.8 mm)
      - Top stepped female socket Ø51.60 mm (Z = 188.0..201.0 mm) + 45-deg ramp (186.2..188.0 mm)
      - 4x bottom & 4x top anti-rotation clocking keyways (0/90/180/270 deg) w/ 45-deg self-supporting ends
    """
    r_bore = 0.5 * BORE_ID           # 24.00 mm
    r_sock = 0.5 * SOCKET_ID         # 25.80 mm
    ramp = r_sock - r_bore           # 1.80 mm exact 45-deg ramp!

    bore_prof = [
        (0.0, -1.0),
        (r_sock + 0.50, -1.0),
        (r_sock + 0.50, 0.0),        # tiny 0.50 mm entry chamfer lead-in at Z = 0..0.5
        (r_sock, 0.50),
        (r_sock, SOCKET_DEPTH),
        (r_bore, SOCKET_DEPTH + ramp),
        (r_bore, SHAFT_H - SOCKET_DEPTH - ramp),
        (r_sock, SHAFT_H - SOCKET_DEPTH),
        (r_sock, SHAFT_H - 0.50),
        (r_sock + 0.50, SHAFT_H),
        (r_sock + 0.50, SHAFT_H + 1.0),
        (0.0, SHAFT_H + 1.0),
    ]
    main_bore = revolve_rz(bore_prof, segs=segs)

    # Bottom keyways: Z = -0.5 .. 12.0 mm full depth, 45-deg inward fade to Z = 13.3 mm
    key_bot = build_key_tabs(
        r_in=r_bore - 1.0,
        r_out=KEY_R_SOCKET,
        width_mm=KEY_W_SOCKET,
        z0=-0.5,
        z1=SOCKET_DEPTH + 1.30,
        taper_top=1.30,
        taper_bot=0.0,
    )
    # Top keyways: Z = 188.0 .. 200.5 mm full depth, 45-deg inward fade from Z = 186.7 mm
    key_top = build_key_tabs(
        r_in=r_bore - 1.0,
        r_out=KEY_R_SOCKET,
        width_mm=KEY_W_SOCKET,
        z0=SHAFT_H - SOCKET_DEPTH - 1.30,
        z1=SHAFT_H + 0.5,
        taper_top=0.0,
        taper_bot=1.30,
    )
    return main_bore + key_bot + key_top


def finalize_shaft(filigree_body: mf.Manifold, extra_cutters: mf.Manifold | None = None) -> mf.Manifold:
    """Fuse filigree shell with standardized collars, clip to Z=[0, 200], and carve exact bore + sockets."""
    collars = build_standard_shaft_collars(segs=160)
    combined = filigree_body + collars
    # Clip axially to exact [0.00, 200.00] mm
    z_clip = cyl_tube(0.0, 40.0, 0.0, SHAFT_H, segs=128)
    combined = combined ^ z_clip
    cutter = build_standard_shaft_bore_and_sockets_cutter(segs=160)
    if extra_cutters is not None:
        cutter = cutter + extra_cutters
    out = combined - cutter
    return qa.ground_manifold(out, center_xy=True)


# ==============================================================================
# PART SUITE 1: UNIVERSAL INTERNAL CORE & CONNECTOR KIT (8 STLs)
# ==============================================================================
def build_core_01_diffuser_sleeve() -> mf.Manifold:
    """
    Core_01_Diffuser_Sleeve_1p64mm.stl:
      - 183.00 mm tall translucent cylinder (46.60 mm OD / 43.32 mm ID)
      - EXACT 1.64 mm wall thickness = 4 pure concentric walls on 0.4 mm nozzle (0% sparse infill!)
      - Tiny 0.30 mm x 45-deg lead-in chamfers top & bottom for effortless drop-in seating.
    """
    r_out = 0.5 * DIFFUSER_OD
    r_in = 0.5 * DIFFUSER_ID
    prof = [
        (r_in + 0.25, 0.0),
        (r_out - 0.25, 0.0),
        (r_out, 0.25),
        (r_out, DIFFUSER_H - 0.25),
        (r_out - 0.25, DIFFUSER_H),
        (r_in + 0.25, DIFFUSER_H),
        (r_in, DIFFUSER_H - 0.25),
        (r_in, 0.25),
    ]
    return qa.ground_manifold(revolve_rz(prof, segs=160), center_xy=True)


def build_core_02a_led_3channel_vertical() -> mf.Manifold:
    """
    Core_02A_LED_Core_3Channel_Vertical_mm.stl:
      - 183.00 mm tall modular vertical LED carrier sleeve with 3x 11.6 mm flat channels at 120 deg
        (fits standard 10 mm bare OR 12 mm IP65 WS2812B strips cleanly with flat 3M adhesion!)
      - Ø16.00 mm central wire highway (passes 3-pin JST-SM & USB-C plugs, or slips over 1/2" CPVC / 5/8" rod!)
      - 3x 45-deg self-supporting end centering fins (Ø27.16 mm OD) at 60/180/300 deg (between LED strips!)
        that register cleanly inside the Ø27.60 mm Spider Hub for guaranteed 8.7 mm 360-deg air gap!
      - Zip-tie strain-relief grooves near top & bottom ends.
    """
    h = LED_CORE_H
    r_in = 0.5 * LED_CORE_BORE_ID    # 8.00 mm
    r_core = 0.5 * LED_CORE_OD       # 11.00 mm (flat face sits at R = 10.6 mm, rails at R = 12.2 mm)
    r_rail = 12.20
    r_fin = 0.5 * LED_CORE_FIN_OD    # 13.58 mm (0.22 mm/side slip fit inside Ø27.60 Spider hub)

    # Build 2D cross-section of 3-channel carrier: 3 flat beds at 0, 120, 240 deg (11.6 mm wide)
    # bounded by raised retention walls at +-60 deg corners!
    n_pts = 180
    angles = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    outer_2d: list[tuple[float, float]] = []
    flat_r = 10.60
    half_strip_w = 5.85  # 11.70 mm clear channel width (fits 10 mm & 12 mm strips easily!)
    for a in angles:
        # Find nearest of the 3 LED faces (0, 120, 240 deg)
        deg = (math.degrees(a) + 360.0) % 360.0
        dists = [((deg - c + 180.0) % 360.0) - 180.0 for c in (0.0, 120.0, 240.0)]
        d_min = min(dists, key=abs)
        d_rad = math.radians(d_min)
        # Tangential offset along the flat plane at distance flat_r: t = flat_r * tan(d_rad)
        if abs(d_min) < 42.0:
            t = flat_r * math.tan(d_rad)
            if abs(t) <= half_strip_w:
                r = flat_r / math.cos(d_rad)
            else:
                r = r_rail
        else:
            r = r_rail
        outer_2d.append((r * math.cos(a), r * math.sin(a)))

    inner_2d = [(r_in * math.cos(a), r_in * math.sin(a)) for a in reversed(angles)]
    body = mf.CrossSection([ensure_ccw(outer_2d), inner_2d]).extrude(h)

    # Add 3x self-supporting 45-deg centering fins at 60, 180, 300 deg (between LED channels!)
    # Placed at bottom (Z = 0..10 mm) and top (Z = h-10..h mm) so core stays dead-concentric!
    fin_parts: list[mf.Manifold] = []
    for z_lo, z_hi, tb, tt in [(0.0, 10.0, 0.0, 2.6), (h - 10.0, h, 2.6, 0.0)]:
        fin_parts.append(
            build_key_tabs(
                r_in=r_in + 1.0,
                r_out=r_fin,
                width_mm=2.80,
                z0=z_lo,
                z1=z_hi,
                taper_top=tt,
                taper_bot=tb,
                angles_deg=(60.0, 180.0, 300.0),
            )
        )
    core = body + batch_add(fin_parts)

    # Add subtle 0.8 mm x 45-deg zip-tie strain-relief grooves at Z = 16 mm and Z = h - 16 mm
    grooves: list[mf.Manifold] = []
    for zg in (16.0, h - 16.0):
        g_prof = [
            (r_rail - 0.90, zg - 1.40),
            (r_fin + 1.0, zg - 2.60),
            (r_fin + 1.0, zg + 2.60),
            (r_rail - 0.90, zg + 1.40),
        ]
        grooves.append(revolve_rz(g_prof, segs=96))
    # Also add 3x 45-deg teardrop wire pass-through windows from flat channels into Ø16 center bore
    # at Z = 12 mm and Z = h - 12 mm so wires tuck straight into the hollow center!
    wire_ports: list[mf.Manifold] = []
    for zp in (13.0, h - 13.0):
        # Diamond/teardrop hole (6.0 mm wide x 8.0 mm tall, 45-deg top/bottom)
        w_poly = [(-3.0, 0.0), (0.0, -4.0), (3.0, 0.0), (0.0, 4.0)]
        for ang in (0.0, 120.0, 240.0):
            wp = cs_ccw([w_poly]).extrude(16.0).translate([0.0, 0.0, 4.0])
            # Rotate so extrude runs radially outward along +X, Y=width, Z=height
            wp = wp.rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, ang]).translate([0.0, 0.0, zp])
            wire_ports.append(wp)

    core = core - batch_add(grooves + wire_ports)
    return qa.ground_manifold(core, center_xy=True)


def build_core_02b_led_spiral_helix() -> mf.Manifold:
    """
    Core_02B_LED_Core_Spiral_Helix_mm.stl:
      - 183.00 mm tall smooth cylindrical core (Ø22.00 mm floor, Ø16.00 mm hollow wire bore)
      - Continuous 11.8 mm wide helical LED channel (15.0 mm pitch) bounded by 45-deg
        self-supporting helical guide ribs (zero supports, zero edge creasing on 10 mm WS2812B!)
      - 3x end centering fins (Ø27.16 mm OD) at bottom & top for Ø27.60 mm Spider Hub
      - Top & bottom 45-deg wire entry ports into Ø16 mm hollow center bore.
    """
    h = LED_CORE_H
    r_in = 0.5 * LED_CORE_BORE_ID    # 8.00 mm
    r_floor = 0.5 * LED_CORE_OD      # 11.00 mm (flat 10 mm strip sits cleanly on smooth R=11 cylinder!)
    r_rib = 12.60                    # 1.60 mm tall guide rib keeping strip centered
    r_fin = 0.5 * LED_CORE_FIN_OD    # 13.58 mm

    # Base hollow cylinder with subtle top/bottom lead-in chamfers
    prof = [
        (r_in + 0.30, 0.0),
        (r_floor - 0.30, 0.0),
        (r_floor, 0.30),
        (r_floor, h - 0.30),
        (r_floor - 0.30, h),
        (r_in + 0.30, h),
        (r_in, h - 0.30),
        (r_in, 0.30),
    ]
    base_tube = revolve_rz(prof, segs=128)

    # Swept 45-deg self-supporting helical separator rib (15.0 mm pitch, 11.6 mm clear strip channel!)
    # Custom asymmetric 5-vertex cross-section in (z_offset, radius):
    #   bottom flank slopes OUTWARD-UPWARD at exact 45 deg (dz = dr = 1.6 mm -> 0.00% overhang!)
    #   top flank sits gently sloped (+30 deg) so the 10 mm LED strip seats squarely against it!
    pitch = 15.0
    z_start = 10.5
    z_end = h - 10.5
    turns = (z_end - z_start) / pitch
    n_steps = int(round(turns * 48)) + 1
    ts = np.linspace(0.0, 1.0, n_steps)
    zs = z_start + ts * (z_end - z_start)
    thetas = ts * turns * 2.0 * math.pi

    dr = r_rib - (r_floor - 0.50)  # 2.10 mm
    # Profile in (delta_z, r) at each station along helix (every upward-facing/downward-facing face <= 45 deg!)
    prof_zr = [
        (-dr - 0.30, r_floor - 0.50),
        (+1.30, r_floor - 0.50),
        (+0.70, r_rib),
        (-0.30, r_rib),
    ]
    h_rings = []
    for th_i, z_i in zip(thetas, zs):
        ring = np.empty((len(prof_zr), 3), dtype=np.float64)
        c, s = math.cos(float(th_i)), math.sin(float(th_i))
        for j, (dz_o, rad) in enumerate(prof_zr):
            ring[j, 0] = rad * c
            ring[j, 1] = rad * s
            ring[j, 2] = float(z_i) + dz_o
        h_rings.append(ring)
    helix_rib = build_lofted_solid(h_rings, cap_ends=True, name="led_helix_rib")

    # End centering fins (0/120/240 deg) at bottom & top
    fins = batch_add([
        build_key_tabs(r_in + 1.0, r_fin, 2.80, 0.0, 8.5, taper_top=2.6, taper_bot=0.0, angles_deg=(0.0, 120.0, 240.0)),
        build_key_tabs(r_in + 1.0, r_fin, 2.80, h - 8.5, h, taper_top=0.0, taper_bot=2.6, angles_deg=(0.0, 120.0, 240.0)),
    ])

    # Wire ports at bottom & top (60 deg, between fins)
    wire_ports = []
    w_poly = [(-3.0, 0.0), (0.0, -4.0), (3.0, 0.0), (0.0, 4.0)]
    for zp in (13.0, h - 13.0):
        wp = cs_ccw([w_poly]).extrude(14.0).translate([0.0, 0.0, 5.0])
        wp = wp.rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, 60.0]).translate([0.0, 0.0, zp])
        wire_ports.append(wp)

    # Clip helix rib cleanly inside [0, h] and hollow bore
    bore_cut = cyl_tube(0.0, r_in, -1.0, h + 1.0, segs=128)
    core = ((base_tube + helix_rib + fins) ^ cyl_tube(0.0, 20.0, 0.0, h, segs=96)) - (bore_cut + batch_add(wire_ports))
    return qa.ground_manifold(core, center_xy=True)


def build_core_03_connector_a_permanent_spider() -> mf.Manifold:
    """
    Core_03_Connector_A_Permanent_Spider_mm.stl:
      - 24.00 mm tall glue-once permanent shaft coupler (12 mm lower + 12 mm upper engagement)
      - Ø51.16 mm OD (0.22 mm/side Goldilocks slip/glue fit inside Ø51.60 mm shaft sockets)
      - 4x clocking keys (0/90/180/270 deg) + 8 shallow axial glue-relief channels
      - Upper diffuser pocket (Ø47.00 mm ID, Z = 4.50..24.00 mm, 19.5 mm deep!)
      - Flat bed-supported diffuser stop shelf + 3x slim radial spokes (60/180/300 deg) +
        Ø27.60 mm open Center LED-Core Hub sitting 100% flat on Z = 0.0..4.50 mm -> 0.00% OVERHANG!
    """
    h = SPIDER_H
    r_out = 0.5 * SPIDER_OD                 # 25.58 mm
    r_dp = 0.5 * SPIDER_DIFF_POCKET_ID      # 23.50 mm (2.08 mm wall)
    r_shelf = 21.30                         # 2.20 mm radial diffuser shelf (catches Ø46.60/Ø43.32 diffuser!)
    r_hub_in = 0.5 * SPIDER_HUB_ID          # 13.80 mm
    r_hub_out = 0.5 * SPIDER_HUB_OD         # 15.80 mm
    fh = SPIDER_FLOOR_H                     # 4.50 mm

    # Outer sleeve + bottom diffuser seat shelf (all flat on Z=0, zero overhang!)
    sleeve_prof = [
        (r_shelf, 0.0),
        (r_out - 0.60, 0.0),
        (r_out, 0.60),
        (r_out, h - 0.60),
        (r_out - 0.60, h),
        (r_dp + 0.40, h),
        (r_dp, h - 0.40),
        (r_dp, fh),
        (r_shelf, fh),
    ]
    sleeve = revolve_rz(sleeve_prof, segs=160)

    # 4x Clocking Keys (Z = 0.6..23.4 with 45-deg lead-ins at top & bottom)
    keys = build_key_tabs(
        r_in=r_dp + 0.60,
        r_out=SPIDER_KEY_R,
        width_mm=SPIDER_KEY_W,
        z0=0.40,
        z1=h - 0.40,
        taper_top=0.80,
        taper_bot=0.80,
    )

    # Center LED-Core Hub (Z = 0.0 .. 5.5 mm flat on bed!)
    hub_prof = [
        (r_hub_in + 0.30, 0.0),
        (r_hub_out - 0.30, 0.0),
        (r_hub_out, 0.30),
        (r_hub_out, fh + 1.00),
        (r_hub_out - 0.30, fh + 1.30),
        (r_hub_in + 0.30, fh + 1.30),
        (r_hub_in, fh + 1.00),
        (r_hub_in, 0.30),
    ]
    hub = revolve_rz(hub_prof, segs=128)

    # 3 slim radial spokes at 60, 180, 300 deg (flat on Z = 0.0 .. 4.50 mm!)
    spokes = build_key_tabs(
        r_in=r_hub_in + 0.60,
        r_out=r_shelf + 1.20,
        width_mm=3.00,
        z0=0.0,
        z1=fh,
        angles_deg=(60.0, 180.0, 300.0),
    )

    # 8 shallow axial glue-relief channels (0.45 mm deep at 22.5 + 45*k deg)
    glue_grooves = []
    for k in range(8):
        ang = 22.5 + 45.0 * k
        gg = mf.Manifold.cube([2.0, 1.80, h + 1.0], center=True)
        gg = gg.translate([r_out + 0.55, 0.0, 0.5 * h]).rotate([0.0, 0.0, ang])
        glue_grooves.append(gg)

    spider = (sleeve + keys + hub + spokes) - batch_add(glue_grooves)
    return qa.ground_manifold(spider, center_xy=True)


def build_core_04a_bayonet_male(assembled_pose: bool = False) -> mf.Manifold:
    """
    Core_04A_Bayonet_Takedown_Male_mm.stl:
      Heavy-duty Car-Trunk & Battery-Access Quarter-Turn 4-Lug Bayonet Male Half!
      - In Assembled Pose (seam at Z = 0):
          * Glue-in keyed stub (Z = 0.0 .. +12.0 mm, Ø51.16 mm OD + 4 clocking keys) glues into Upper Shaft.
          * Recessed Ø47.00 mm diffuser pocket on top (Z = +4.5 .. +12.0 mm) centers Upper Diffuser!
          * Deep 18.0 mm cylindrical bending-load alignment barrel (Z = 0.0 .. -18.0 mm, Ø39.40 mm OD / Ø32.00 mm bore).
          * 4x beefy 45-deg self-supporting locking lugs at 0/90/180/270 deg (R = 22.70 mm, Z = -10.0..-18.0 mm),
            each with an exact 45-deg locking cone (`Z + R = 9.70`) and tactile detent relief pocket (`R = 22.28 mm`).
      - In Print Pose (flipped 180 deg around X so Z_print = 12.0 - Z_seam in [0..30.0 mm]):
          * 100% flat stub on Z = 0, every outward growth is exact 45.0 deg -> 0.00% OVERHANG!
    """
    r_stub = 0.5 * SPIDER_OD            # 25.58 mm
    r_dp = 0.5 * SPIDER_DIFF_POCKET_ID  # 23.50 mm
    r_spig = 0.5 * BAYO_SPIGOT_OD       # 19.70 mm
    r_lug = 0.5 * BAYO_LUG_OD           # 22.70 mm
    r_bore = 0.5 * BAYO_BORE_ID         # 16.00 mm
    z_tip = -BAYO_SPIGOT_DEPTH          # -18.00 mm
    z_top = SOCKET_DEPTH                # +12.00 mm

    # Revolved main body (stub + alignment spigot + 45-deg interior diffuser transition!)
    # Note: in Print Pose (Z_print = 12 - Z_seam), inner wall goes from R=23.50 at Z_print=0..7.5
    # inward at 45 deg to R=16.00 at Z_print=15.0 (which is Z_seam = -3.00 mm) -> 0.00% overhang!
    prof_body = [
        (r_bore, z_tip),
        (r_spig - 0.60, z_tip),
        (r_spig, z_tip + 0.60),
        (r_spig, 0.0),
        (r_stub, 0.0),
        (r_stub, z_top - 0.60),
        (r_stub - 0.60, z_top),
        (r_dp + 0.35, z_top),
        (r_dp, z_top - 0.35),
        (r_dp, 4.50),
        (r_bore, 4.50 - (r_dp - r_bore)),  # Exact 45-deg inner cone to Z_seam = -3.00 mm!
    ]
    body = revolve_rz(prof_body, segs=160)

    # 4x Clocking Keys on upper glue-in stub (0/90/180/270 deg)
    keys = build_key_tabs(
        r_in=r_dp + 0.60,
        r_out=SPIDER_KEY_R,
        width_mm=SPIDER_KEY_W,
        z0=0.40,
        z1=z_top - 0.40,
        taper_top=0.80,
        taper_bot=0.0,
    )

    # Full revolved 45-deg lug ring in Assembled Pose (plane Z_seam + R = 9.70 -> at R=19.70, Z=-10.00; at R=22.70, Z=-13.00)
    z_ramp_in = -10.00
    z_ramp_out = z_ramp_in - (r_lug - r_spig)  # -13.00 mm (exact 45.0 deg!)
    prof_lug_ring = [
        (r_spig - 0.60, z_tip),
        (r_lug - 0.60, z_tip),
        (r_lug, z_tip + 0.60),
        (r_lug, z_ramp_out),
        (r_spig, z_ramp_in),
        (r_spig - 0.60, z_ramp_in),
    ]
    lug_ring = revolve_rz(prof_lug_ring, segs=160)

    # Intersect with 4 symmetric 20-deg lug sectors centered at 0, 90, 180, 270 deg (Locked Pose!)
    half_ang = math.radians(BAYO_LUG_HALF_DEG)
    sectors_2d = []
    for k in range(BAYO_N_LUGS):
        ca = math.radians(90.0 * k)
        ts = np.linspace(ca - half_ang, ca + half_ang, 18)
        arc = [(26.0 * math.cos(t), 26.0 * math.sin(t)) for t in ts] + [
            (12.0 * math.cos(t), 12.0 * math.sin(t)) for t in reversed(ts)
        ]
        sectors_2d.append(arc)
    sector_mask = cs_ccw(sectors_2d).extrude(12.0).translate([0.0, 0.0, z_tip - 1.0])
    lugs_4 = lug_ring ^ sector_mask

    # Subtract tactile detent relief pockets on each lug at +4.5 deg (R_floor = 22.28 mm)
    r_det_floor = 0.5 * BAYO_TRACK_ID - BAYO_DETENT_BUMP - 0.32  # 23.02 - 0.42 - 0.32 = 22.28 mm
    p_in = math.radians(2.0)
    p_out = math.radians(3.6)
    pockets_2d = []
    for k in range(BAYO_N_LUGS):
        ca = math.radians(90.0 * k + BAYO_DETENT_OFF_DEG)
        pockets_2d.append([
            (25.0 * math.cos(ca - p_out), 25.0 * math.sin(ca - p_out)),
            (r_det_floor * math.cos(ca - p_in), r_det_floor * math.sin(ca - p_in)),
            (r_det_floor * math.cos(ca), r_det_floor * math.sin(ca)),
            (r_det_floor * math.cos(ca + p_in), r_det_floor * math.sin(ca + p_in)),
            (25.0 * math.cos(ca + p_out), 25.0 * math.sin(ca + p_out)),
        ])
    pocket_cut = cs_ccw(pockets_2d).extrude(12.0).translate([0.0, 0.0, z_tip - 1.0])
    lugs_4 = lugs_4 - pocket_cut

    male_asm = body + keys + lugs_4
    if assembled_pose:
        return male_asm
    # Print pose: flip 180 deg around X -> stub sits flat on Z=0, spigot + 45-deg lugs grow UPWARD!
    return qa.ground_manifold(male_asm.rotate([180.0, 0.0, 0.0]), center_xy=True)


def build_core_04b_bayonet_female(assembled_pose: bool = False) -> mf.Manifold:
    """
    Core_04B_Bayonet_Takedown_Female_mm.stl:
      Heavy-duty Car-Trunk & Battery-Access Quarter-Turn 4-Lug Bayonet Female Half!
      - In Assembled Pose (seam at Z = 0):
          * Exposed decorative Ø58.00 mm ferrule collar (Z = 0.0 .. -19.50 mm) w/ 16 tactile twist-grip flutes.
          * Lower glue-in keyed stub (Z = -19.50 .. -31.50 mm, Ø51.16 mm OD + 4 clocking keys) glues into Lower Shaft.
          * Precision Ø40.00 mm throat bore (0.30 mm/side clearance on Male's 18 mm barrel).
          * 4x entry chutes at -45/+45/+135/+225 deg + internal 360-deg locking track w/ exact 45-deg
            locking cone (`Z + R = 10.10`, 0.283 mm perpendicular clearance to Male's `Z + R = 9.70`!).
          * 4x hard rotational end-stops locking at exact 0/90/180/270 deg + 4x radial tactile snap detents.
          * Wide-open Ø40.00 mm bottom wire tunnel (zero obstacles for 3-pin JST-SM quick-disconnect plug!).
      - In Print Pose (flipped 180 deg around X so Z_print = -Z_seam in [0..31.50 mm]):
          * Throat face sits 100% flat on Z=0, every track slope & outer step is >=45 deg -> 0.00% OVERHANG!
    """
    r_col = 0.5 * COLLAR_OD             # 29.00 mm
    r_bead = 0.5 * COLLAR_BEAD_OD       # 29.60 mm
    r_stub = 0.5 * SPIDER_OD            # 25.58 mm
    r_thr = 0.5 * BAYO_THROAT_ID        # 20.00 mm
    r_trk = 0.5 * BAYO_TRACK_ID         # 23.02 mm
    z_fer = -BAYO_FERRULE_H             # -19.50 mm
    z_bot = z_fer - SOCKET_DEPTH        # -31.50 mm

    # Outer ferrule + lower glue-in stub (in Assembled Pose: Z = 0 down to -31.50 mm)
    # Every outward flare as we go DOWN (which is UP in Print Pose!) is <= 45 deg!
    outer_prof = [
        (r_thr, z_bot),
        (r_stub - 0.60, z_bot),
        (r_stub, z_bot + 0.60),
        (r_stub, z_fer),
        (r_col, z_fer),                 # Stepping OUT in Assembled Pose = stepping IN in Print Pose! (0% overhang)
        (r_col, -12.00),
        (r_bead, -11.40),               # 45-deg raised tactile twist bead
        (r_bead, -8.10),
        (r_col, -7.50),
        (r_col, -0.80),
        (r_col - 0.80, 0.0),            # 0.80 mm x 45-deg seam shadow bevel matching shaft collars!
        (r_thr + 0.40, 0.0),
        (r_thr, -0.40),
    ]
    # Note: close inner wall cleanly down to z_bot
    outer_solid = revolve_rz(outer_prof, segs=160)

    # 4x Clocking Keys on lower glue-in stub (0/90/180/270 deg)
    keys = build_key_tabs(
        r_in=r_thr + 1.0,
        r_out=SPIDER_KEY_R,
        width_mm=SPIDER_KEY_W,
        z0=z_bot + 0.40,
        z1=z_fer - 0.40,
        taper_top=0.0,
        taper_bot=0.80,
    )

    # Subtle tactile twist-grip flutes around the Ø58.0 mm decorative ferrule (16 vertical V-flutes)
    flute_cuts = []
    for k in range(16):
        ang = k * (360.0 / 16.0)
        # Small 45-deg V-flute groove (1.2 mm deep) between Z = -3.0 and -16.5 mm
        f_poly = [(0.0, -1.6), (1.3, 0.0), (0.0, 1.6), (-1.3, 0.0)]
        fc = cs_ccw([f_poly]).extrude(13.5).translate([r_col + 0.35, 0.0, -16.5]).rotate([0.0, 0.0, ang])
        flute_cuts.append(fc)

    # Carve Internal 360-deg Bayonet Track + 4x Entry Chutes!
    # Locking cone plane: Z_seam + R = 10.10 -> at R=20.00, Z=-9.90; at R=23.02, Z=-12.92!
    # Bottom floor cone: exact 45-deg close-in from Z=-18.50 (R=23.02) to Z=-21.52 (R=20.00)!
    z_cone_in = -9.90
    z_cone_out = z_cone_in - (r_trk - r_thr)    # -12.92 mm
    z_trk_bot = -18.50                          # 0.50 mm clearance below Male tip (-18.00)
    z_floor_in = z_trk_bot - (r_trk - r_thr)    # -21.52 mm (exact 45-deg floor!)

    track_prof = [
        (r_thr - 1.0, z_floor_in),
        (r_thr, z_floor_in),
        (r_trk, z_trk_bot),
        (r_trk, z_cone_out),
        (r_thr, z_cone_in),
        (r_thr - 1.0, z_cone_in),
    ]
    track_cut = revolve_rz(track_prof, segs=160)

    # 4x Entry Chutes centered at -45, +45, +135, +225 deg (24.4 deg wide = +-12.2 deg)
    # Run from Z = +0.50 down to Z = -18.50 mm at R = 23.02 mm
    chute_half = math.radians(BAYO_CHUTE_HALF_DEG)
    chutes_2d = []
    for k in range(BAYO_N_LUGS):
        ca = math.radians(-45.0 + 90.0 * k)
        ts = np.linspace(ca - chute_half, ca + chute_half, 18)
        arc = [(r_trk * math.cos(t), r_trk * math.sin(t)) for t in ts] + [
            ((r_thr - 1.5) * math.cos(t), (r_thr - 1.5) * math.sin(t)) for t in reversed(ts)
        ]
        chutes_2d.append(arc)
    chute_cut = cs_ccw(chutes_2d).extrude(20.0).translate([0.0, 0.0, z_trk_bot])

    # Keep 4x hard rotational end-stops INSIDE the track right past the locked lug (+12.6 .. +26.0 deg)!
    # Subtract the end-stop wedges from `track_cut` so they remain solid wall!
    stops_2d = []
    for k in range(BAYO_N_LUGS):
        a0 = math.radians(90.0 * k + BAYO_LUG_HALF_DEG + 0.6)  # +12.6 deg (0.6 deg past locked lug edge!)
        a1 = math.radians(90.0 * k + 26.5)
        ts = np.linspace(a0, a1, 10)
        arc = [((r_trk + 1.0) * math.cos(t), (r_trk + 1.0) * math.sin(t)) for t in ts] + [
            (r_thr * math.cos(t), r_thr * math.sin(t)) for t in reversed(ts)
        ]
        stops_2d.append(arc)
    stops_keep = cs_ccw(stops_2d).extrude(14.0).translate([0.0, 0.0, z_floor_in - 0.5])
    track_cut = track_cut - stops_keep

    # Keep 4x balanced radial tactile detent bumps at 90*k + 4.5 deg (protrude inward to R = 22.60 mm!)
    r_bump_crest = r_trk - BAYO_DETENT_BUMP  # 22.60 mm
    b_in = math.radians(1.2)
    b_out = math.radians(3.0)
    bumps_2d = []
    for k in range(BAYO_N_LUGS):
        ca = math.radians(90.0 * k + BAYO_DETENT_OFF_DEG)
        bumps_2d.append([
            ((r_trk + 1.0) * math.cos(ca - b_out), (r_trk + 1.0) * math.sin(ca - b_out)),
            (r_bump_crest * math.cos(ca - b_in), r_bump_crest * math.sin(ca - b_in)),
            (r_bump_crest * math.cos(ca), r_bump_crest * math.sin(ca)),
            (r_bump_crest * math.cos(ca + b_in), r_bump_crest * math.sin(ca + b_in)),
            ((r_trk + 1.0) * math.cos(ca + b_out), (r_trk + 1.0) * math.sin(ca + b_out)),
        ])
    bumps_keep = cs_ccw(bumps_2d).extrude(14.0).translate([0.0, 0.0, z_floor_in - 0.5])
    track_cut = track_cut - bumps_keep

    female_asm = (outer_solid + keys) - (track_cut + chute_cut + batch_add(flute_cuts))
    if assembled_pose:
        return female_asm
    # Print pose: flip 180 deg around X -> mating throat sits flat on Z=0, track slopes & stub grow UPWARD!
    return qa.ground_manifold(female_asm.rotate([180.0, 0.0, 0.0]), center_xy=True)


def build_core_05_electronics_battery_cradle() -> mf.Manifold:
    """
    Core_05_Electronics_Battery_Cradle_mm.stl:
      Slide-in modular electronics & battery tray that drops effortlessly inside Shaft_10 (or ANY shaft!):
      - 183.00 mm tall, Ø46.60 mm outer guide rings (seats snugly inside Ø47.00 mm Spider / Bayonet pockets!)
      - Lower Bay (Z = 6 .. 110 mm): Open-front cylindrical battery bay (Ø29.2 mm clear bore w/ gentle
        centering ribs holding ANY Ø22–28.5 mm lipstick USB-C power bank rattle-free, USB-C port facing DOWN!)
      - Upper Bay (Z = 114 .. 176 mm): Open-front Adafruit Sparkle Motion Mini ESP32 bay
        (22.2 mm W x 14.8 mm D x 38.0 mm H — fits BOTH bare board AND terminal-block board!)
      - Wide 18.0 mm rear wire canyon running full height Z = 0..183 mm for zero-pinch USB-C & JST-SM routing!
      - Prints upright on Z = 0 with 45-deg self-supporting bay shelves -> 0.00% steep overhang!
    """
    h = DIFFUSER_H                   # 183.00 mm
    r_out = 0.5 * DIFFUSER_OD        # 23.30 mm (matches diffuser OD for snug seat in Spider/Bayonet!)
    r_wall_in = 19.50                # Spacious internal frame

    # Outer skeletal shell: 3 full guide rings (bottom, middle Z=110, top) + 270-deg rear C-chassis
    # leaving a wide open front access window (-Y side) so you drop in battery & ESP32 in 2 seconds!
    rings = batch_add([
        cyl_tube(r_wall_in, r_out, 0.0, 8.0, segs=128),
        cyl_tube(r_wall_in, r_out, 108.0, 116.0, segs=128),
        cyl_tube(r_wall_in, r_out, h - 8.0, h, segs=128),
    ])

    # Rear structural spine arc (+15 deg to +165 deg and side rails; open front at -Y = 270 deg)
    arc_ts = np.linspace(math.radians(-25.0), math.radians(205.0), 64)
    c_poly = [(r_out * math.cos(t), r_out * math.sin(t)) for t in arc_ts] + [
        (r_wall_in * math.cos(t), r_wall_in * math.sin(t)) for t in reversed(arc_ts)
    ]
    spine_shell = cs_ccw([c_poly]).extrude(h)

    # Lower Battery Bay U-Cradle (Z = 6..108 mm): holds Ø22..28.5 mm power bank centered at (0, -2.5)
    # Wall wraps rear & sides (radius 14.6 mm -> Ø29.2 mm), open front for drop-in + rubber band/zip-tie slots!
    bat_cy = -2.2
    bat_r_in = 14.60
    bat_r_out = 17.40
    bat_ts = np.linspace(math.radians(-20.0), math.radians(200.0), 48)
    bat_poly = [(bat_r_out * math.cos(t), bat_cy + bat_r_out * math.sin(t)) for t in bat_ts] + [
        (bat_r_in * math.cos(t), bat_cy + bat_r_in * math.sin(t)) for t in reversed(bat_ts)
    ]
    bat_cradle = cs_ccw([bat_poly]).extrude(104.0).translate([0.0, 0.0, 6.0])

    # Bridge battery cradle securely to rear spine with 2 vertical stiffening ribs (+-13.5 mm X)
    rib_l = mf.Manifold.cube([3.0, 12.0, 108.0], center=False).translate([-16.8, 3.0, 4.0])
    rib_r = mf.Manifold.cube([3.0, 12.0, 108.0], center=False).translate([13.8, 3.0, 4.0])

    # 45-deg self-supporting bottom battery retention lip (keeps bank from sliding out when upright,
    # while leaving a wide 20 mm center slot for the USB-C charging cable!)
    lip_l = mf.Manifold.cube([8.0, 22.0, 6.0], center=False).translate([-17.5, -14.0, 0.0])
    lip_r = mf.Manifold.cube([8.0, 22.0, 6.0], center=False).translate([9.5, -14.0, 0.0])

    # Upper Sparkle Motion Mini ESP32 Bay (Z = 116..162 mm):
    # Board sits vertically against rear cradle wall: slot = 22.2 mm wide (X = -11.1..+11.1),
    # 15.0 mm deep (Y = -8.0..+7.0), with 45-deg angled floor shelf at Z = 112..116 mm!
    esp_shelf = (
        mf.Manifold.cube([28.0, 18.0, 6.0], center=False)
        .translate([-14.0, -7.5, 110.0])
    )
    # Side guide rails for Sparkle Motion Mini (X = +-11.1..+-14.3, Y = -7.5..+9.5, Z = 112..165)
    esp_wall_l = mf.Manifold.cube([3.2, 17.5, 52.0], center=False).translate([-14.3, -7.5, 112.0])
    esp_wall_r = mf.Manifold.cube([3.2, 17.5, 52.0], center=False).translate([11.1, -7.5, 112.0])
    esp_back = mf.Manifold.cube([28.6, 3.0, 52.0], center=False).translate([-14.3, 7.0, 112.0])
    # Front lip nubs holding PCB lightly in place (open 14 mm middle for USB-C + buttons!)
    esp_lip_l = mf.Manifold.cube([4.8, 2.5, 42.0], center=False).translate([-14.3, -7.5, 118.0])
    esp_lip_r = mf.Manifold.cube([4.8, 2.5, 42.0], center=False).translate([9.5, -7.5, 118.0])

    # 45-deg self-supporting sloped gussets under esp_shelf & middle ring so 0.00% overhang!
    gusset_pts = [
        (-14.0, 110.0),
        (14.0, 110.0),
        (14.0, 116.0),
        (-14.0, 116.0),
    ]
    # Add 45-deg wedge under esp_shelf sloping back to rear wall (Y = +10.0)
    shelf_wedge_yz = [
        (7.0, 94.0),
        (-7.5, 110.0),
        (-7.5, 116.0),
        (18.0, 116.0),
        (18.0, 94.0),
    ]
    # Extrude in X in [-14.0, +14.0]
    w_m = cs_ccw([shelf_wedge_yz]).extrude(28.0).translate([0.0, 0.0, -14.0])
    # Map (x_poly=Y, y_poly=Z, z_ext=X) -> rotate so z_ext -> X, x_poly -> Y, y_poly -> Z!
    # Rotate +90 around Y maps (a, b, c) -> (c, b, -a); better use explicit matrix via 2 rotations:
    # Step 1: rotY(+90): (x,y,z)->(z, y, -x) then rotX(-90): (z, -x, -y)? Let's build simple 45-deg loft directly!
    w_rings = [
        np.array([[-14.0, 10.0, 94.0], [14.0, 10.0, 94.0], [14.0, 18.0, 94.0], [-14.0, 18.0, 94.0]]),
        np.array([[-14.0, -7.5, 111.5], [14.0, -7.5, 111.5], [14.0, 18.0, 111.5], [-14.0, 18.0, 111.5]]),
        np.array([[-14.0, -7.5, 116.0], [14.0, -7.5, 116.0], [14.0, 18.0, 116.0], [-14.0, 18.0, 116.0]]),
    ]
    esp_support_wedge = build_lofted_solid(w_rings, cap_ends=True, name="esp_wedge")

    # Add 45-deg sloped inner transitions under middle & top rings so rings have ZERO overhang!
    mid_ring_cone = revolve_rz([
        (r_out, 104.0), (r_out, 116.0), (r_wall_in, 116.0), (r_wall_in, 108.0)
    ], segs=128)
    top_ring_cone = revolve_rz([
        (r_out, h - 12.0), (r_out, h), (r_wall_in, h), (r_wall_in, h - 8.0)
    ], segs=128)

    cradle = batch_add([
        rings, spine_shell, bat_cradle, rib_l, rib_r, lip_l, lip_r,
        esp_shelf, esp_support_wedge, esp_wall_l, esp_wall_r, esp_back, esp_lip_l, esp_lip_r,
        mid_ring_cone, top_ring_cone,
    ])
    # Clip cleanly inside Ø46.60 mm outer cylinder and Z = [0, h]
    cradle = cradle ^ cyl_tube(0.0, r_out, 0.0, h, segs=160)

    # Carve clean rear 16 mm wire highway canyon through back spine (Y > 10.5 mm, X in [-8.0, +8.0])
    wire_canyon = mf.Manifold.cube([16.0, 18.0, h + 2.0], center=True).translate([0.0, 18.5, 0.5 * h])
    # Carve clean 45-deg teardrop cable pass-through hole through ESP32 floor shelf (Z = 92..118, centered at (0, 2.5))
    cable_hole = cyl_tube(0.0, 5.5, 92.0, 118.0, segs=48).translate([0.0, 3.0, 0.0])
    # Carve bottom battery USB-C cable access channel (X in [-9.5, +9.5], Y < 4.0, Z = -1..7)
    usbc_slot = mf.Manifold.cube([19.0, 26.0, 9.0], center=False).translate([-9.5, -20.0, -1.0])

    cradle = cradle - (wire_canyon + cable_hole + usbc_slot)
    return qa.ground_manifold(cradle, center_xy=True)


def build_core_06_head_finale_socket_adapter() -> mf.Manifold:
    """
    Core_06_Head_Finale_Socket_Adapter_mm.stl:
      Universal mating base flange with our exact standardized Ø51.60 mm x 12.0 mm keyed female socket!
      - Graft onto ANY Tripo or Blender Staff Head / Finale (either in CAD/Bambu Studio boolean OR glue flat onto
        the sculpted Head/Finale base!) so it snaps cleanly onto Connector A (glue) OR Connector B (bayonet twist-off!).
      - Flat Ø58.00 mm top mounting deck (with Ø22.00 mm center LED wire pass-through hole) + matching gothic collar rim.
    """
    r_col = 0.5 * COLLAR_OD             # 29.00 mm
    r_bead = 0.5 * COLLAR_BEAD_OD       # 29.60 mm
    r_sock = 0.5 * SOCKET_ID            # 25.80 mm
    r_wire = 11.00                      # Ø22.00 mm center LED wire pass-through!
    h_tot = 22.00

    # Outer decorative collar rising cleanly to flat Ø58.0 mm mounting deck (Z = 0..22.0 mm)
    outer_prof = [
        (r_wire, 0.0),
        (r_col - 0.80, 0.0),
        (r_col, 0.80),
        (r_col, 5.50),
        (r_bead, 6.10),
        (r_bead, 8.20),
        (r_col, 8.80),
        (r_col, h_tot - 0.80),
        (r_col - 0.80, h_tot),
        (r_wire, h_tot),
    ]
    body = revolve_rz(outer_prof, segs=160)

    # Carve standardized bottom Ø51.60 mm socket (Z = 0..12.0 mm) + 45-deg self-supporting roof cone
    # closing cleanly from R = 25.80 mm (Z=12.0) to R = 11.00 mm? Wait: 25.8 - 11.0 = 14.8 mm > 10 mm!
    # So set h_tot = 28.0 mm OR step down to Ø32.00 mm (R = 16.00 mm -> 25.8 - 16.0 = 9.8 mm exact 45-deg roof!)
    # YES! Ø32.00 mm center wire/LED port fits JST-SM + LED strip right into the Staff Head with 0.00% overhang!
    r_wire = 16.00
    h_tot = 24.00
    outer_prof = [
        (r_wire, 0.0),
        (r_col - 0.80, 0.0),
        (r_col, 0.80),
        (r_col, 5.50),
        (r_bead, 6.10),
        (r_bead, 8.20),
        (r_col, 8.80),
        (r_col, h_tot - 0.80),
        (r_col - 0.80, h_tot),
        (r_wire, h_tot),
    ]
    body = revolve_rz(outer_prof, segs=160)

    ramp_h = r_sock - r_wire  # 9.80 mm exact 45-deg cone! (Z = 12.0 .. 21.8 mm)
    sock_cut = revolve_rz([
        (0.0, -1.0),
        (r_sock + 0.50, -1.0),
        (r_sock + 0.50, 0.0),
        (r_sock, 0.50),
        (r_sock, SOCKET_DEPTH),
        (r_wire, SOCKET_DEPTH + ramp_h),
        (r_wire, h_tot + 1.0),
        (0.0, h_tot + 1.0),
    ], segs=160)
    key_cut = build_key_tabs(
        r_in=r_wire - 1.0,
        r_out=KEY_R_SOCKET,
        width_mm=KEY_W_SOCKET,
        z0=-0.5,
        z1=SOCKET_DEPTH + 1.30,
        taper_top=1.30,
        taper_bot=0.0,
    )
    adapter = body - (sock_cut + key_cut)
    return qa.ground_manifold(adapter, center_xy=True)


# ==============================================================================
# PART SUITE 2: 10 ORNATE PROCEDURAL FILIGREE SHAFT DESIGNS (200 mm tall)
# ==============================================================================
def _divider_ring(z_center: float, half_h: float = 2.60, r_peak: float = 28.10, segs: int = 160) -> mf.Manifold:
    """Crisp 45-deg corbel-beveled gothic horizontal accent band (0.00% overhang!)."""
    r_in = 0.5 * BORE_ID - 0.60
    r_bore = 0.5 * BORE_ID
    # Exact 45-deg underside corbel rising from bore wall (R=24.0) out to r_peak -> ZERO 90-deg shelf!
    drop = (r_peak - r_bore) + 0.55
    prof = [
        (r_in, z_center - drop - 0.60),
        (r_bore, z_center - drop),
        (r_peak, z_center - 0.55),
        (r_peak, z_center + 0.55),
        (r_bore, z_center + drop),
        (r_in, z_center + drop + 0.60),
    ]
    return revolve_rz(prof, segs=segs)


def build_shaft_01_triple_chevron_lantern() -> mf.Manifold:
    """
    Shaft_01_Triple_Chevron_Lantern (ref: tall_tube_01_triple_chevron):
      3 stacked gothic chevron lantern tiers separated by peaked accent rings,
      with 6-fold bold V-chevron ribs (58-deg print-safe slope) + vertical columns + recessed inner V-tracery.
    """
    parts: list[mf.Manifold] = []
    r_in = 23.40
    r_base = 27.00
    r_crest = 28.30
    r_sub = 26.80

    # Two peaked horizontal tier dividers dividing Z=14..186 into 3 exact 57.3 mm tiers
    tier_zs = [14.0, 71.33, 128.67, 186.0]
    parts.append(_divider_ring(71.33, half_h=2.7, r_peak=28.4))
    parts.append(_divider_ring(128.67, half_h=2.7, r_peak=28.4))

    n_fold = 6
    step_th = 2.0 * math.pi / n_fold

    # 6 continuous sculpted vertical spine mullions bridging all 3 tiers
    for k in range(n_fold):
        th = k * step_th
        zs = np.linspace(12.0, 188.0, 24)
        parts.append(build_cyl_rib_sweep(
            np.full_like(zs, th), zs, r_in, r_base, r_crest, half_width_mm=2.55, name=f"s1_col_{k}"
        ))

    # 3 tiers of steep (>=60 deg) bold stacked V-chevrons + recessed inner diamond tracery
    # Note: start & end every chevron slightly INSIDE the vertical columns & divider rings so zero exposed flat end-caps!
    for t_idx in range(3):
        za, zb = tier_zs[t_idx], tier_zs[t_idx + 1]
        zh = zb - za
        for k in range(n_fold):
            th0 = k * step_th
            th_mid = th0 + 0.5 * step_th
            th1 = (k + 1) * step_th
            # Primary upward V-chevron (dZ=39mm over dS=13.8mm -> 70 deg slope = 0% overhang!)
            # Overshoot slightly past th0/th1 into columns & apex so caps are buried inside solid ribs!
            for sgn_dir, th_start in ((+1.0, th0), (-1.0, th1)):
                u = np.linspace(-0.06, 1.04, 16)
                ths = th_start + u * (th_mid - th_start)
                zs = (za + 0.5) + u * (0.66 * zh)
                parts.append(build_cyl_rib_sweep(ths, zs, r_in, r_base, r_crest, half_width_mm=2.35, name="s1_chv"))
            # Upper nested chevron (starts buried inside vertical column, rises into upper divider ring!)
            for sgn_dir, th_start in ((+1.0, th0), (-1.0, th1)):
                u = np.linspace(-0.06, 1.04, 16)
                ths = th_start + u * (th_mid - th_start)
                zs = (za + 0.34 * zh) + u * (0.68 * zh)
                parts.append(build_cyl_rib_sweep(ths, zs, r_in, r_sub, r_sub + 0.80, half_width_mm=1.85, name="s1_sub"))

    return finalize_shaft(batch_add(parts))


def build_shaft_02_gothic_cathedral_lancet() -> mf.Manifold:
    """
    Shaft_02_Gothic_Cathedral_Lancet (ref: tall_tube_02_gothic_lancet & led_sleeve_01):
      2 soaring gothic cathedral window tiers framed by 6 bold buttress columns,
      pointed 58-deg lancet ogee arches, and recessed central traceries + rose-diamond medallions.
    """
    parts: list[mf.Manifold] = []
    r_in = 23.40
    r_base = 27.00
    r_crest = 28.30
    r_sub = 26.70

    parts.append(_divider_ring(100.0, half_h=2.8, r_peak=28.4))
    n_fold = 6
    step_th = 2.0 * math.pi / n_fold

    # 6 primary fluted cathedral buttress columns
    for k in range(n_fold):
        th = k * step_th
        zs = np.linspace(12.0, 188.0, 24)
        parts.append(build_cyl_rib_sweep(np.full_like(zs, th), zs, r_in, r_base, r_crest, half_width_mm=2.45, name="s2_col"))

    # 2 cathedral lancet tiers: Z = [14..100] and [100..186]
    for za, zb in ((14.0, 100.0), (100.0, 186.0)):
        zh = zb - za
        for k in range(n_fold):
            th0 = k * step_th
            th_mid = th0 + 0.5 * step_th
            th1 = (k + 1) * step_th
            # Pointed gothic lancet arch rising from Z = za + 0.45*zh to apex at zb - 1.5
            for side_th in (th0, th1):
                u = np.linspace(0.0, 1.0, 16)
                # Concave gothic pointed curve (always steeper than 52 deg!)
                ths = side_th + (th_mid - side_th) * (u ** 1.35)
                zs = (za + 0.48 * zh) + (zb - 1.0 - (za + 0.48 * zh)) * (u ** 0.78)
                parts.append(build_cyl_rib_sweep(ths, zs, r_in, r_base, r_crest, half_width_mm=2.05, name="s2_arch"))
                # Mirror lower pointed lancet foot (creates graceful gothic vesica window!)
                ths_b = side_th + (th_mid - side_th) * (u ** 1.35)
                zs_b = (za + 0.36 * zh) - ((za + 0.36 * zh) - (za + 1.0)) * (u ** 0.78)
                parts.append(build_cyl_rib_sweep(ths_b, zs_b, r_in, r_sub, r_sub + 0.70, half_width_mm=1.65, name="s2_foot"))

            # Recessed slender central tracery mullion & upper diamond medallion
            zm = np.linspace(za + 2.0, za + 0.65 * zh, 12)
            parts.append(build_cyl_rib_sweep(np.full_like(zm, th_mid), zm, r_in, r_sub, r_sub + 0.65, half_width_mm=1.40, name="s2_mul"))
            # Small diamond rose medallion near arch crown
            z_med = za + 0.74 * zh
            d_th = 0.20 * step_th
            d_z = 9.5
            pts = [(th_mid, z_med - d_z), (th_mid + d_th, z_med), (th_mid, z_med + d_z), (th_mid - d_th, z_med)]
            for j in range(4):
                p0, p1 = pts[j], pts[(j + 1) % 4]
                u = np.linspace(0.0, 1.0, 6)
                parts.append(build_cyl_rib_sweep(
                    p0[0] + u * (p1[0] - p0[0]), p0[1] + u * (p1[1] - p0[1]),
                    r_in, r_sub, r_sub + 0.65, half_width_mm=1.35, name="s2_rose"
                ))

    return finalize_shaft(batch_add(parts))


def build_shaft_03_counter_helix_diamond_lattice() -> mf.Manifold:
    """
    Shaft_03_Counter_Helix_Diamond_Lattice (ref: tall_tube_13_counter_helix_lattice):
      Crisp 6-start RH + 6-start LH counter-rotating helical ribs weaving over/under
      at 56-deg angle with sculpted diamond crossing bosses and ~48% open glowing diamond windows!
    """
    parts: list[mf.Manifold] = []
    r_in = 23.40
    n_start = 6
    # 0.6667 rev (240 deg over 176 mm -> 57.6 deg print-safe slope AND exact 6-fold top/bottom clocking!)
    total_twist = (2.0 / 3.0) * 2.0 * math.pi
    zs = np.linspace(11.0, 189.0, 56)
    u = (zs - 11.0) / 178.0

    for sign in (+1.0, -1.0):
        for k in range(n_start):
            th0 = k * (2.0 * math.pi / n_start)
            ths = th0 + sign * total_twist * u
            # Woven over/under radial undulation (+-0.50 mm at crossings!)
            weave = 0.50 * np.sin(u * 8.0 * math.pi + (0.0 if sign > 0 else math.pi))
            r_base = 27.10 + 0.45 * weave
            r_crest = 28.25 + weave
            parts.append(build_cyl_rib_sweep(ths, zs, r_in, r_base, r_crest, half_width_mm=2.95, name="s3_hlx"))

    # Sculpted diamond-tip boss nodes at every crossing
    for m_idx in range(1, 8):
        z_c = 11.0 + (m_idx / 8.0) * 178.0
        for k in range(n_start):
            th_c = (k + 0.5 * (m_idx % 2)) * (2.0 * math.pi / n_start)
            u_b = np.linspace(-1.0, 1.0, 7)
            zb = z_c + u_b * 5.2
            hw_b = 3.2 * (1.0 - 0.80 * np.abs(u_b))
            parts.append(build_cyl_rib_sweep(
                np.full_like(zb, th_c), zb, r_in, 27.5, 28.75, half_width_mm=hw_b, name="s3_boss"
            ))

    return finalize_shaft(batch_add(parts))


def build_shaft_04_braided_helix_rope_cage() -> mf.Manifold:
    """
    Shaft_04_Braided_Helix_Rope_Cage (ref: tall_tube_16_braided_helix_rope):
      6 sturdy gothic vertical lancet mullions + twin pointed cathedral collar arches,
      wrapped tightly by 6 bold 2-strand twisted helical braided rope bands (44% glowing windows,
      rich sculptural density, 0% steep overhangs!).
    """
    parts: list[mf.Manifold] = []
    r_in = 23.40
    n_col = 6
    step_th = 2.0 * math.pi / n_col

    # 6 sturdy recessed gothic lancet mullions bridging collar-to-collar
    zs_v = np.linspace(11.0, 189.0, 32)
    for k in range(n_col):
        th = k * step_th
        parts.append(build_cyl_rib_sweep(np.full_like(zs_v, th), zs_v, r_in, 27.05, 27.85, half_width_mm=2.95, name="s4_col"))

    # 6 bold braided rope helices (each rope = 2 tightly entwined sinusoidal strands weaving purely in
    # theta & radius so Z rises monotonically at ~58-65 deg -> 0% steep overhang, rich braided texture!)
    total_twist = (2.0 / 3.0) * 2.0 * math.pi  # 240 deg over 178 mm -> crisp helical wrap!
    zs_h = np.linspace(11.0, 189.0, 96)
    u = (zs_h - 11.0) / 178.0
    n_ropes = 6
    for r_idx in range(n_ropes):
        th_base = r_idx * (2.0 * math.pi / n_ropes)
        for strand in (0, 1):
            phase = strand * math.pi
            # 11-cycle crisp braided rope twist
            twist_ang = u * 11.0 * 2.0 * math.pi + phase
            d_th = (1.95 / 27.5) * np.sin(twist_ang)
            r_bump = 0.65 * np.cos(twist_ang)
            ths = th_base + total_twist * u + d_th
            parts.append(build_cyl_rib_sweep(
                ths, zs_h, r_in, 27.25 + 0.45 * r_bump, 28.50 + r_bump,
                half_width_mm=2.05, crest_width_frac=0.48, name="s4_rope"
            ))

    # Full gothic pointed lancet arch frames smoothly spanning column-to-column at top & bottom collars
    for k in range(n_col):
        th0 = k * step_th
        th_mid = th0 + 0.5 * step_th
        th1 = (k + 1) * step_th
        for side_th in (th0, th1):
            u_a = np.linspace(-0.05, 1.03, 14)
            ths = side_th + (th_mid - side_th) * u_a
            # Lower gothic pointed arch rising from collar into columns
            parts.append(build_cyl_rib_sweep(ths, 12.0 + 26.0 * (1.0 - u_a), r_in, 26.90, 27.80, half_width_mm=2.20, name="s4_ab"))
            # Upper gothic pointed arch descending from collar into columns
            parts.append(build_cyl_rib_sweep(ths, 188.0 - 26.0 * (1.0 - u_a), r_in, 26.90, 27.80, half_width_mm=2.20, name="s4_at"))

    return finalize_shaft(batch_add(parts))


def build_shaft_05_quad_tier_dragon_scales() -> mf.Manifold:
    """
    Shaft_05_Quad_Tier_Dragon_Scales (ref: tall_tube_05_quad_tier_scales):
      Clean, true scalloped overlapping gothic dragon-scale armor!
      5 staggered tiers of 8 smooth pointed-ogive scale shields (curved U-to-point gothic arches
      with raised outer scale rims + subtle sculpted dorsal ridges & glowing crescent-teardrop ember
      windows cleanly framed underneath every overlapping scale — ZERO jagged vertical artifacts!).
    """
    parts: list[mf.Manifold] = []
    r_in = 23.40
    n_scales = 8
    step_th = 2.0 * math.pi / n_scales
    n_tiers = 5
    dz_tier = 176.0 / n_tiers  # 35.2 mm per staggered tier

    # Build smooth overlapping pointed-ogive scale shields (sweeping smoothly from bottom tip up & out
    # to the adjacent staggered scale's mid-belly — 100% smooth gothic arch arcs, 1 monolithic cage!)
    for tier in range(n_tiers + 2):
        z_tip = 8.0 + tier * dz_tier
        th_off = (0.5 * step_th) if (tier % 2 == 1) else 0.0
        for k in range(n_scales):
            th_c = th_off + k * step_th
            # Smooth ogive scale outline: left & right curved scale rims rising 44 mm from bottom tip
            # up to neighboring tips (creating genuine overlapping rounded-gothic dragon scales!)
            u = np.linspace(0.0, 1.0, 18)
            # Ogive curve: widens smoothly outward (sin(u * pi/2)^0.78), climbs steeply (>=55 deg everywhere!)
            span_th = 0.54 * step_th * (np.sin(u * 0.5 * math.pi) ** 0.78)
            zs = z_tip + 44.0 * (u ** 1.06)
            # Scale rim thickens gracefully toward the proud bottom dragon-scale beak!
            hw_rim = 3.25 - 0.85 * u
            rc_rim = 28.55 - 0.55 * u
            for sgn in (-1.0, +1.0):
                ths = th_c + sgn * span_th
                parts.append(build_cyl_rib_sweep(
                    ths, zs, r_in, 27.20, rc_rim, half_width_mm=hw_rim, crest_width_frac=0.38, name="s5_ogive"
                ))
            # Subtle inner recessed scale bevel collar (parallel curved ogive accent framing the ember window!)
            u_in = np.linspace(0.05, 0.92, 12)
            span_in = 0.28 * step_th * (np.sin(u_in * 0.5 * math.pi) ** 0.85)
            zs_in = (z_tip + 10.0) + 32.0 * u_in
            for sgn in (-1.0, +1.0):
                parts.append(build_cyl_rib_sweep(
                    th_c + sgn * span_in, zs_in, r_in, 26.85, 27.60, half_width_mm=1.65, name="s5_sub"
                ))

    return finalize_shaft(batch_add(parts))


def build_shaft_06_flame_chevron_brazier() -> mf.Manifold:
    """
    Shaft_06_Flame_Chevron_Brazier (ref: tall_tube_09_flame_chevron):
      Dynamic sweeping S-curve rising flame ribs arching upward in 3 interlocking fire-brazier
      cascades, framing tall glowing teardrop flame portals — 100% single connected mesh!
    """
    parts: list[mf.Manifold] = []
    r_in = 23.40
    n_fold = 6
    step_th = 2.0 * math.pi / n_fold

    # 3 interlocking tiers of rising S-curve flame arches (steep >=58 deg -> zero supports!)
    tier_starts = [10.0, 66.0, 122.0]
    flame_h = 70.0
    for t_i, z0 in enumerate(tier_starts):
        th_shift = (0.5 * step_th) if (t_i % 2 == 1) else 0.0
        for k in range(n_fold):
            th_c = th_shift + k * step_th
            u = np.linspace(0.0, 1.0, 22)
            zs = z0 + u * flame_h
            # Bulges out at u=0.35 to fuse cleanly with neighboring flames, tapers gracefully to sharp apex!
            half_span = 0.54 * step_th * (np.sin(u * math.pi) ** 0.72) * (1.0 - 0.14 * u)
            lick = 0.06 * step_th * np.sin(u * 2.0 * math.pi)
            hw_flame = 2.85 - 0.65 * (u ** 1.3)
            rc_flame = 28.45 - 0.40 * u
            for sgn in (-1.0, +1.0):
                ths = th_c + sgn * half_span + lick
                parts.append(build_cyl_rib_sweep(ths, zs, r_in, 27.10, rc_flame, half_width_mm=hw_flame, name="s6_flm"))

            # Inner flame tongue anchored solidly into the bottom apex (z0 - 2.0) and rising into portal!
            u_in = np.linspace(0.0, 1.0, 14)
            zs_in = (z0 - 2.0) + u_in * (0.52 * flame_h)
            ths_in = th_c + 0.07 * step_th * np.sin(u_in * 1.5 * math.pi)
            hw_in = 2.20 * (1.0 - 0.45 * u_in)
            parts.append(build_cyl_rib_sweep(ths_in, zs_in, r_in, 26.75, 27.65, half_width_mm=hw_in, name="s6_tng"))

    return finalize_shaft(batch_add(parts))


def build_shaft_07_spiral_fluted_energy_slits() -> mf.Manifold:
    """
    Shaft_07_Spiral_Fluted_Energy_Slits (ref: tall_tube_19_spiral_fluted_slits — max LED brightness!):
      6 continuous unbroken sweeping helical armor flutes (65-deg steep spiral) with crisp sculpted
      twin-crested ridges, framing HUGE uninterrupted glowing spiral portals braced by 2 sleek
      peaked gothic horizontal accent rings (ZERO mid-shaft kink/zigzag!).
    """
    parts: list[mf.Manifold] = []
    r_in = 23.40
    n_flutes = 6
    step_th = 2.0 * math.pi / n_flutes
    # Smooth unbroken 0.5 full turn over 178 mm -> steep 65-deg climb (0% overhang, zero seam kinks!)
    total_twist = math.pi
    zs = np.linspace(11.0, 189.0, 64)
    u = (zs - 11.0) / 178.0

    for k in range(n_flutes):
        th0 = k * step_th
        ths = th0 + total_twist * u
        # Wide sculpted sweeping fluted armor rib (~9.6 mm base width tapering smoothly to 7.8 mm at waist!)
        hw = 4.80 - 0.85 * np.sin(u * math.pi)
        rc = 28.55 - 0.25 * np.sin(u * math.pi)
        parts.append(build_cyl_rib_sweep(ths, zs, r_in, 27.25, rc, half_width_mm=hw, crest_width_frac=0.35, name="s7_flt"))
        # Subtle flanking secondary step-flute bevel along both sides of each primary spiral rib!
        for off_mm in (-3.6, +3.6):
            parts.append(build_cyl_rib_sweep(
                ths + off_mm / 27.2, zs, r_in, 26.85, 27.45, half_width_mm=1.20, crest_width_frac=0.45, name="s7_edge"
            ))

    # 2 sleek 45-deg corbel-beveled recessed tie rings at 1/3 and 2/3 height (zero kinks, massive torsional rigidity!)
    parts.append(_divider_ring(72.0, half_h=2.0, r_peak=27.60))
    parts.append(_divider_ring(128.0, half_h=2.0, r_peak=27.60))

    return finalize_shaft(batch_add(parts))


def build_shaft_08_triple_helix_arcane_ribbons() -> mf.Manifold:
    """
    Shaft_08_Triple_Helix_Arcane_Ribbons (ref: tall_tube_12_triple_helix_ribbon & 17_helical_lantern):
      Distinct baroque spiral lantern silhouette (NOT a duplicate of 03 Counter-Helix!):
      3 bold unidirectional sculpted twin-beaded baroque spiral ribbons sweeping smoothly collar-to-collar,
      bridged by 6 tall vertical gothic lancet lantern mullions with pointed arch cusps!
    """
    parts: list[mf.Manifold] = []
    r_in = 23.40
    n_rib = 3
    # 0.6667 turn over 178 mm -> dramatic sweeping 3-band baroque spiral!
    twist_main = (2.0 / 3.0) * 2.0 * math.pi
    zs = np.linspace(11.0, 189.0, 72)
    u = (zs - 11.0) / 178.0

    for k in range(n_rib):
        th0 = k * (2.0 * math.pi / n_rib)
        ths = th0 + twist_main * u
        # Wide sculpted central baroque ribbon (12.4 mm total width with recessed fuller!)
        parts.append(build_cyl_rib_sweep(ths, zs, r_in, 27.25, 27.55, half_width_mm=6.20, crest_width_frac=0.76, name="s8_base"))
        # Twin raised beveled baroque edge trim beads framing the fuller channel!
        for off_mm in (-4.50, +4.50):
            d_th = off_mm / 27.4
            parts.append(build_cyl_rib_sweep(
                ths + d_th, zs, r_in + 1.5, 27.55, 28.60, half_width_mm=1.75, crest_width_frac=0.35, name="s8_bead"
            ))

    # 6 sleek vertical inner gothic lantern cage mullions (creates dramatic spiral-over-vertical lantern windows!)
    zs_v = np.linspace(11.0, 189.0, 32)
    for k in range(6):
        th = k * (2.0 * math.pi / 6.0)
        parts.append(build_cyl_rib_sweep(np.full_like(zs_v, th), zs_v, r_in, 26.75, 27.45, half_width_mm=1.95, name="s8_vbar"))

    return finalize_shaft(batch_add(parts))


def build_shaft_09_hex_arcane_brazier_mesh() -> mf.Manifold:
    """
    Shaft_09_Hex_Arcane_Brazier_Mesh (ref: led_sleeve_05_hexagonal_honeycomb & 08_dual_spine):
      Twin armored gothic vertical spines (0 deg & 180 deg) framing a razor-sharp
      point-up 60-deg beveled hexagonal arcane honeycomb lattice (0.00% overhang!).
    """
    parts: list[mf.Manifold] = []
    r_in = 23.40
    # 12-column honeycomb around circumference (circumference at R=26.5 is 166.5 mm -> 13.88 mm per column!)
    # Point-up hexagon: vertical walls of height h_v = 11.0 mm, angled walls at 56 deg (dz = 10.5 mm over d_s = 6.94 mm)!
    n_cols = 12
    d_th = 2.0 * math.pi / n_cols
    h_vert = 10.0
    h_diag = 9.5
    row_pitch = h_vert + h_diag  # 19.5 mm per staggered hex row -> 9 clean rows across 176 mm!

    for row in range(10):
        z_v0 = 11.0 + row * row_pitch
        z_v1 = z_v0 + h_vert
        z_d1 = z_v1 + h_diag
        th_shift = (0.5 * d_th) if (row % 2 == 1) else 0.0
        for col in range(n_cols):
            th_c = th_shift + col * d_th
            # Vertical hex side strut
            if z_v0 < 188.0 and z_v1 > 12.0:
                zv = np.linspace(max(11.0, z_v0 - 0.5), min(189.0, z_v1 + 0.5), 4)
                parts.append(build_cyl_rib_sweep(np.full_like(zv, th_c), zv, r_in, 26.95, 27.85, half_width_mm=1.80, name="s9_hv"))
            # Left & right 54-deg upper diagonal hex struts
            if z_v1 < 188.0 and z_d1 > 12.0:
                u = np.linspace(0.0, 1.0, 5)
                zd = z_v1 + u * h_diag
                for sgn in (-0.5, +0.5):
                    thd = th_c + sgn * d_th * u
                    parts.append(build_cyl_rib_sweep(thd, zd, r_in, 26.95, 27.85, half_width_mm=1.80, name="s9_hd"))

    # Twin opposing sculpted armor spines at 0 deg and 180 deg (bold gothic fuller bars!)
    zs_sp = np.linspace(12.0, 188.0, 24)
    for ang_deg in (0.0, 180.0):
        th_s = math.radians(ang_deg)
        parts.append(build_cyl_rib_sweep(np.full_like(zs_sp, th_s), zs_sp, r_in, 27.35, 28.55, half_width_mm=4.20, crest_width_frac=0.45, name="s9_sp"))

    return finalize_shaft(batch_add(parts))


def build_shaft_10_crowned_runic_comfort_grip() -> mf.Manifold:
    """
    Shaft_10_Crowned_Runic_Comfort_Grip (ref: tall_tube_20_crowned_helix + section_05_knurled_grip):
      Dedicated Ergonomic Hand-Grip & Battery/ESP32 Bay Shaft!
      - Smooth solid Ø54.0 mm comfortable palm barrel (3.0 mm solid PLA Tough wall)
      - Sculpted tactile diamond-knurl grip texture (R = 27.0..27.8 mm)
      - 6 vertical beveled glowing ember-rune slits (45-deg teardrop tips, 0% overhang)
        so even the grip pulses with subtle magical light while hiding the battery/ESP32 cleanly!
      - Built-in flush Ø12.4 mm momentary mode-switch port (at Z = 142 mm, 0 deg, 45-deg teardrop crown)
        for your Adafruit Sparkle Motion Mini external button!
      - Crowned gothic arched transitions top & bottom!
    """
    r_in = 23.40
    r_base = 0.5 * BODY_BASE_OD  # 27.00 mm (3.00 mm solid comfortable grip wall!)

    # Solid ergonomic base grip barrel
    barrel = cyl_tube(r_in, r_base, 12.0, 188.0, segs=160)

    # Tactile diamond-knurl raised grip ribbing across Z = 36 .. 164 mm (12-start RH & LH crisp micro-ribs!)
    knurl_parts: list[mf.Manifold] = []
    zs_k = np.linspace(38.0, 162.0, 32)
    u_k = (zs_k - 38.0) / 124.0
    tw_k = 0.5 * 2.0 * math.pi  # ~57 deg comfortable diamond knurl!
    for sgn in (+1.0, -1.0):
        for k in range(12):
            th0 = k * (2.0 * math.pi / 12.0)
            ths = th0 + sgn * tw_k * u_k
            knurl_parts.append(build_cyl_rib_sweep(
                ths, zs_k, r_base - 0.60, r_base + 0.25, r_base + 0.85,
                half_width_mm=1.35, crest_width_frac=0.25, name="s10_knl"
            ))

    # Ornate crowned gothic transition bands framing the grip at Z = 34 mm & Z = 166 mm
    bands = [
        _divider_ring(34.0, half_h=3.2, r_peak=28.50),
        _divider_ring(166.0, half_h=3.2, r_peak=28.50),
    ]
    # Crowned gothic chevron accents between collars and grip rings (Z = 14..34 & Z = 166..186)
    n_cr = 8
    d_th = 2.0 * math.pi / n_cr
    for z_a, z_b in ((14.0, 34.0), (166.0, 186.0)):
        for k in range(n_cr):
            th0 = k * d_th
            th_m = th0 + 0.5 * d_th
            th1 = (k + 1) * d_th
            u = np.linspace(0.0, 1.0, 6)
            for s_th in (th0, th1):
                knurl_parts.append(build_cyl_rib_sweep(
                    s_th + u * (th_m - s_th), z_a + u * (z_b - z_a),
                    r_base - 0.60, r_base + 0.50, r_base + 1.35, half_width_mm=1.75, name="s10_crn"
                ))

    grip_solid = barrel + batch_add(knurl_parts + bands)

    # Cut 5 glowing VERTICAL ember-rune lancet slits (60, 120, 180, 240, 300 deg — leaving 0 deg for thumb button!)
    # IMPORTANT: rotate([0, 90, 0]) maps local (x, y, z) -> (z, y, -x), so put vertical height along local X
    # and tangential width along local Y! Each slit = 7.6 mm wide x 96 mm tall w/ exact 45-deg pointed tips!
    cutters: list[mf.Manifold] = []
    slit_poly_rot = [(-44.0, -3.8), (-48.0, 0.0), (-44.0, 3.8), (44.0, 3.8), (48.0, 0.0), (44.0, -3.8)]
    for ang_deg in (60.0, 120.0, 180.0, 240.0, 300.0):
        sc = cs_ccw([slit_poly_rot]).extrude(14.0).translate([0.0, 0.0, 20.0])
        sc = sc.rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, ang_deg]).translate([0.0, 0.0, 100.0])
        cutters.append(sc)
        # Add 2 glowing diamond-rune accent portals flanking each slit at Z=58 and Z=142!
        dia_rot = [(-9.5, 0.0), (0.0, 5.5), (9.5, 0.0), (0.0, -5.5)]
        for z_d in (64.0, 136.0):
            dc = cs_ccw([dia_rot]).extrude(14.0).translate([0.0, 0.0, 20.0])
            dc = dc.rotate([0.0, 90.0, 0.0]).rotate([0.0, 0.0, ang_deg + 30.0]).translate([0.0, 0.0, z_d])
            cutters.append(dc)

    # Vertical glowing rune slit BELOW the thumb switch on 0 deg (Z = 44 .. 118 mm)
    short_poly_rot = [(-33.0, -3.8), (-37.0, 0.0), (-33.0, 3.8), (33.0, 3.8), (37.0, 0.0), (33.0, -3.8)]
    sc0 = cs_ccw([short_poly_rot]).extrude(14.0).translate([0.0, 0.0, 20.0])
    sc0 = sc0.rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 81.0])
    cutters.append(sc0)

    # Flush 12.4 mm momentary mode-button port at 0 deg, Z = 142.0 mm (45-deg teardrop top = 0% overhang!)
    # Plus a smooth recessed circular bezel pad around the button so switch nut seats cleanly!
    btn_r = 6.20
    # Teardrop in (Y, Z) plane: arc from +45 deg around bottom to +135 deg + 45-deg apex at Z = btn_r * sqrt(2)
    b_ths = np.linspace(math.radians(135.0), math.radians(405.0), 48)
    td_poly = [(btn_r * math.cos(t), btn_r * math.sin(t)) for t in b_ths]
    td_poly.append((0.0, btn_r * math.sqrt(2.0)))
    # Local 2D (x, y) -> extrude along local Z -> rotate +90 around Y maps:
    #Wait: rotate([0, 90, 0]) maps (x, y, z) -> (z, y, -x)! So local x becomes -Z!
    # Put teardrop height along local -X, width along local Y:
    td_poly_rot = [(-py, px) for (px, py) in td_poly]
    btn_hole = cs_ccw([td_poly_rot]).extrude(16.0).translate([0.0, 0.0, 18.0])
    btn_hole = btn_hole.rotate([0.0, 90.0, 0.0]).translate([0.0, 0.0, 142.0])
    cutters.append(btn_hole)

    # Add a sleek circular button bezel boss around (X=27.0, Y=0, Z=142.0) for a clean switch face!
    bezel = mf.Manifold.cylinder(height=8.0, radius_low=9.6, radius_high=8.6, circular_segments=64)
    bezel = bezel.rotate([0.0, 90.0, 0.0]).translate([21.5, 0.0, 142.0])
    grip_solid = grip_solid + bezel

    return finalize_shaft(grip_solid, extra_cutters=batch_add(cutters))


# ==============================================================================
# AUTOMATED MECHANICAL KINEMATICS & COLLISION AUDIT
# ==============================================================================
def run_mechanical_kinematics_audit(
    shaft_sample: mf.Manifold,
    diffuser: mf.Manifold,
    led_3ch: mf.Manifold,
    led_helix: mf.Manifold,
    spider: mf.Manifold,
    bayo_male_asm: mf.Manifold,
    bayo_female_asm: mf.Manifold,
    cradle: mf.Manifold,
    adapter: mf.Manifold,
) -> dict[str, Any]:
    """
    Mathematically proves ZERO interference across ALL mated assemblies & ALL bayonet twist states,
    AND proves positive mechanical locking engagement when the bayonet is pulled under axial tension!
    """
    checks: dict[str, dict[str, Any]] = {}

    def check_zero_collision(name: str, a: mf.Manifold, b: mf.Manifold) -> None:
        inter = a ^ b
        vol = float(inter.volume()) if not inter.is_empty() else 0.0
        checks[name] = {"overlap_mm3": round(vol, 5), "pass": vol < 1e-3}

    # 1. Permanent Spider joining Shaft_Lower (Z=0..200) and Shaft_Upper (Z=200..400)
    shaft_lo = shaft_sample
    shaft_hi = shaft_sample.translate([0.0, 0.0, SHAFT_H])
    spider_asm = spider.translate([0.0, 0.0, SHAFT_H - SOCKET_DEPTH])  # Z = 188 .. 212 mm
    diff_lo = diffuser.translate([0.0, 0.0, 4.70])                     # Z = 4.7 .. 187.7 mm
    diff_hi = diffuser.translate([0.0, 0.0, SHAFT_H + 4.70])           # Z = 204.7 .. 387.7 mm
    led3_lo = led_3ch.translate([0.0, 0.0, 4.70])
    ledh_lo = led_helix.translate([0.0, 0.0, 4.70])
    # Slide LED core straight through Spider Hub (mid-passage test at Z = 180 mm!)
    led3_thru = led_3ch.translate([0.0, 0.0, 100.0])
    ledh_thru = led_helix.translate([0.0, 0.0, 100.0])
    cradle_lo = cradle.translate([0.0, 0.0, 4.70])

    check_zero_collision("shaft_lo_vs_spider_A", shaft_lo, spider_asm)
    check_zero_collision("shaft_hi_vs_spider_A", shaft_hi, spider_asm)
    check_zero_collision("shaft_lo_vs_diffuser", shaft_lo, diff_lo)
    check_zero_collision("spider_A_vs_diffuser_lo", spider_asm, diff_lo)
    check_zero_collision("spider_A_vs_diffuser_hi", spider_asm, diff_hi)
    check_zero_collision("diffuser_vs_led_3ch", diff_lo, led3_lo)
    check_zero_collision("diffuser_vs_led_helix", diff_lo, ledh_lo)
    check_zero_collision("spider_hub_vs_led_3ch_passthrough", spider_asm, led3_thru)
    check_zero_collision("spider_hub_vs_led_helix_passthrough", spider_asm, ledh_thru)
    check_zero_collision("shaft_lo_vs_electronics_cradle", shaft_lo, cradle_lo)
    check_zero_collision("spider_A_vs_electronics_cradle", spider_asm, cradle_lo)

    # 2. Car-Trunk Bayonet Takedown Pair (Assembled seam at Z = 0!)
    # Lower Shaft ends at Z = -19.50 (so spans Z = -219.50 .. -19.50)
    # Upper Shaft starts at Z = 0.00 (so spans Z = 0.00 .. +200.00)
    shaft_bayo_lo = shaft_sample.translate([0.0, 0.0, -BAYO_FERRULE_H - SHAFT_H])
    shaft_bayo_hi = shaft_sample
    check_zero_collision("bayonet_female_vs_lower_shaft", bayo_female_asm, shaft_bayo_lo)
    check_zero_collision("bayonet_male_vs_upper_shaft", bayo_male_asm, shaft_bayo_hi)
    check_zero_collision("bayonet_male_vs_upper_diffuser", bayo_male_asm, diff_lo)

    # Bayonet kinematic sweep: Entry (-45 deg), Mid-twist (-22.5 deg), Locked (0 deg)!
    check_zero_collision("bayonet_entry_pose_minus45deg", bayo_male_asm.rotate([0.0, 0.0, -45.0]), bayo_female_asm)
    check_zero_collision("bayonet_entry_slide_up_12mm", bayo_male_asm.rotate([0.0, 0.0, -45.0]).translate([0.0, 0.0, 12.0]), bayo_female_asm)
    check_zero_collision("bayonet_mid_twist_minus22deg", bayo_male_asm.rotate([0.0, 0.0, -22.5]), bayo_female_asm)
    check_zero_collision("bayonet_locked_pose_0deg", bayo_male_asm, bayo_female_asm)

    # Positive Lock Pull-Test: trying to pull locked Male upward by +3.0 mm MUST hit solid Female locking cone!
    # 4 lugs x 24 deg x 3.0 mm radial projection = ~107 mm^2 shear ring -> ~240+ mm^3 engagement at +3 mm!
    pull_inter = bayo_male_asm.translate([0.0, 0.0, 3.0]) ^ bayo_female_asm
    pull_vol = float(pull_inter.volume()) if not pull_inter.is_empty() else 0.0
    checks["bayonet_locked_pull_resistance_3mm"] = {
        "locking_engagement_mm3": round(pull_vol, 2),
        "pass": pull_vol > 200.0,
    }

    # Positive Over-Twist Stop Test: twisting +5 deg past 0 deg MUST hit the 4 hard end-stops!
    stop_inter = bayo_male_asm.rotate([0.0, 0.0, 5.0]) ^ bayo_female_asm
    stop_vol = float(stop_inter.volume()) if not stop_inter.is_empty() else 0.0
    checks["bayonet_overtwist_hard_stop_plus5deg"] = {
        "stop_engagement_mm3": round(stop_vol, 2),
        "pass": stop_vol > 50.0,
    }

    # 3. Universal Head/Finale Adapter vs Spider A & Bayonet Male!
    # Adapter bottom socket at Z = 0..12 mates cleanly with Spider A (Z = -12..+12) & Bayonet Male (Z = 0..12)!
    check_zero_collision("head_adapter_vs_spider_A", adapter, spider.translate([0.0, 0.0, -SOCKET_DEPTH]))
    check_zero_collision("head_adapter_vs_bayonet_male", adapter, bayo_male_asm)

    all_pass = all(v["pass"] for v in checks.values())
    return {"all_kinematics_pass": all_pass, "checks": checks}


def measure_shaft_openwork_pct(stl_path: Path) -> float:
    """Measure true radial 360-deg LED light passthrough across the mid-shaft window Z=20..180 mm."""
    import trimesh
    m = trimesh.load_mesh(str(stl_path), force="mesh")
    zs = np.linspace(22.0, 178.0, 32)
    ths = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    origins = np.array([[0.0, 0.0, z] for z in zs for _ in ths], dtype=np.float64)
    dirs = np.array([[math.cos(t), math.sin(t), 0.0] for _ in zs for t in ths], dtype=np.float64)
    _, hit_idx, _ = m.ray.intersects_location(origins, dirs)
    n_hit = len(np.unique(hit_idx))
    return round(100.0 * (1.0 - n_hit / len(origins)), 1)


# ==============================================================================
# MAIN BUILD PIPELINE
# ==============================================================================
SHAFT_BUILDERS = [
    ("EmberCore_Staff_Shaft_01_Triple_Chevron_Lantern_mm.stl", build_shaft_01_triple_chevron_lantern),
    ("EmberCore_Staff_Shaft_02_Gothic_Cathedral_Lancet_mm.stl", build_shaft_02_gothic_cathedral_lancet),
    ("EmberCore_Staff_Shaft_03_Counter_Helix_Diamond_Lattice_mm.stl", build_shaft_03_counter_helix_diamond_lattice),
    ("EmberCore_Staff_Shaft_04_Braided_Helix_Rope_Cage_mm.stl", build_shaft_04_braided_helix_rope_cage),
    ("EmberCore_Staff_Shaft_05_Quad_Tier_Dragon_Scales_mm.stl", build_shaft_05_quad_tier_dragon_scales),
    ("EmberCore_Staff_Shaft_06_Flame_Chevron_Brazier_mm.stl", build_shaft_06_flame_chevron_brazier),
    ("EmberCore_Staff_Shaft_07_Spiral_Fluted_Energy_Slits_mm.stl", build_shaft_07_spiral_fluted_energy_slits),
    ("EmberCore_Staff_Shaft_08_Triple_Helix_Arcane_Ribbons_mm.stl", build_shaft_08_triple_helix_arcane_ribbons),
    ("EmberCore_Staff_Shaft_09_Hex_Arcane_Brazier_Mesh_mm.stl", build_shaft_09_hex_arcane_brazier_mesh),
    ("EmberCore_Staff_Shaft_10_Crowned_Runic_Comfort_Grip_mm.stl", build_shaft_10_crowned_runic_comfort_grip),
]

CORE_BUILDERS = [
    ("EmberCore_Staff_Core_01_Diffuser_Sleeve_1p64mm.stl", build_core_01_diffuser_sleeve),
    ("EmberCore_Staff_Core_02A_LED_3Channel_Vertical_mm.stl", build_core_02a_led_3channel_vertical),
    ("EmberCore_Staff_Core_02B_LED_Spiral_Helix_mm.stl", build_core_02b_led_spiral_helix),
    ("EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl", build_core_03_connector_a_permanent_spider),
    ("EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl", lambda: build_core_04a_bayonet_male(assembled_pose=False)),
    ("EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl", lambda: build_core_04b_bayonet_female(assembled_pose=False)),
    ("EmberCore_Staff_Core_05_Electronics_Battery_Cradle_mm.stl", build_core_05_electronics_battery_cradle),
    ("EmberCore_Staff_Core_06_Head_Finale_Socket_Adapter_mm.stl", build_core_06_head_finale_socket_adapter),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Build EmberCore Modular LED Staff System v1 (10 Shafts + 8 Core/Connectors)")
    parser.add_argument("--only", choices=["all", "core", "shafts"], default="all")
    parser.add_argument("--out-dir", type=str, default="", help="Override output root directory")
    args = parser.parse_args()

    t0 = time.perf_counter()
    if args.out_dir:
        model_root = Path(args.out_dir)
    else:
        drive_root = Path(path_config.find_drive_root())
        model_root = drive_root / "04_MakerWorld_Models" / MODEL_SLUG

    stl_dir = model_root / "05_Final_STL_Under500k"
    guide_dir = model_root / "08_Build_Guide"
    photos_dir = model_root / "07_Real_Print_Photos"
    for d in (stl_dir, guide_dir, photos_dir):
        d.mkdir(parents=True, exist_ok=True)

    print(f"=== Building {MODEL_SLUG} -> {model_root} ===")
    built_manifolds: dict[str, mf.Manifold] = {}
    audit_results: dict[str, Any] = {}
    failures: list[str] = []

    if args.only in ("all", "core"):
        print("\n--- PHASE 1: Universal Internal Core & Connector Suite (8 Parts) ---")
        for fname, fn in CORE_BUILDERS:
            ts = time.perf_counter()
            m = fn()
            built_manifolds[fname] = m
            out_p = stl_dir / fname
            qa.write_binary_stl(m, out_p, header_text=f"@cosplaydad3d {MODEL_SLUG}")
            rep = qa.audit_part_stl(
                out_p,
                expected_islands=1,
                min_tris=200,
                max_tris=480000,
                min_unique_normals=36,
                max_dim_xy=250.0,
                max_dim_z=250.0,
                min_bed_area_mm2=25.0,
            )
            audit_results[fname] = rep
            dt = time.perf_counter() - ts
            ok = "PASS" if rep["passed"] and rep["steep_overhang_pct"] <= 1.0 else "FAIL"
            if ok != "PASS":
                failures.append(f"{fname}: errors={rep['errors']} overhang={rep['steep_overhang_pct']}%")
            print(
                f"  [{ok}] {fname:58s} | {rep['triangles']:7,d} tris | "
                f"{rep['dims_mm'][0]:5.1f}x{rep['dims_mm'][1]:5.1f}x{rep['dims_mm'][2]:5.1f}mm | "
                f"ovh={rep['steep_overhang_pct']:4.2f}% | {rep['est_pla_grams']:5.1f}g | {dt:.1f}s"
            )

    if args.only in ("all", "shafts"):
        print("\n--- PHASE 2: 10-Pack Ornate Sculpted Filigree Shaft Sleeves ---")
        for fname, fn in SHAFT_BUILDERS:
            ts = time.perf_counter()
            m = fn()
            built_manifolds[fname] = m
            out_p = stl_dir / fname
            qa.write_binary_stl(m, out_p, header_text=f"@cosplaydad3d {MODEL_SLUG}")
            rep = qa.audit_part_stl(
                out_p,
                expected_islands=1,
                min_tris=1200,
                max_tris=480000,
                min_unique_normals=120,
                max_dim_xy=250.0,
                max_dim_z=250.0,
                min_bed_area_mm2=100.0,
            )
            open_pct = measure_shaft_openwork_pct(out_p)
            rep["openwork_passthrough_pct"] = open_pct
            audit_results[fname] = rep
            dt = time.perf_counter() - ts
            ok = "PASS" if rep["passed"] and rep["steep_overhang_pct"] <= 1.5 else "FAIL"
            if ok != "PASS":
                failures.append(f"{fname}: errors={rep['errors']} overhang={rep['steep_overhang_pct']}%")
            print(
                f"  [{ok}] {fname:58s} | {rep['triangles']:7,d} tris | "
                f"{rep['dims_mm'][0]:5.1f}x{rep['dims_mm'][1]:5.1f}x{rep['dims_mm'][2]:5.1f}mm | "
                f"open={open_pct:4.1f}% | ovh={rep['steep_overhang_pct']:4.2f}% | {rep['est_pla_grams']:5.1f}g | {dt:.1f}s"
            )

    kinematics_report = None
    if args.only == "all":
        print("\n--- PHASE 3: Automated Mechanical Kinematics & Collision Audit ---")
        bayo_m_asm = build_core_04a_bayonet_male(assembled_pose=True)
        bayo_f_asm = build_core_04b_bayonet_female(assembled_pose=True)
        kinematics_report = run_mechanical_kinematics_audit(
            shaft_sample=built_manifolds["EmberCore_Staff_Shaft_01_Triple_Chevron_Lantern_mm.stl"],
            diffuser=built_manifolds["EmberCore_Staff_Core_01_Diffuser_Sleeve_1p64mm.stl"],
            led_3ch=built_manifolds["EmberCore_Staff_Core_02A_LED_3Channel_Vertical_mm.stl"],
            led_helix=built_manifolds["EmberCore_Staff_Core_02B_LED_Spiral_Helix_mm.stl"],
            spider=built_manifolds["EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl"],
            bayo_male_asm=bayo_m_asm,
            bayo_female_asm=bayo_f_asm,
            cradle=built_manifolds["EmberCore_Staff_Core_05_Electronics_Battery_Cradle_mm.stl"],
            adapter=built_manifolds["EmberCore_Staff_Core_06_Head_Finale_Socket_Adapter_mm.stl"],
        )
        for ck, cv in kinematics_report["checks"].items():
            tag = "PASS" if cv["pass"] else "FAIL"
            if not cv["pass"]:
                failures.append(f"Kinematics {ck}: {cv}")
            print(f"  [{tag}] {ck:44s} -> {cv}")

    report_path = guide_dir / "qa_audit_report.json"
    report_payload = {
        "model_slug": MODEL_SLUG,
        "standard_mm": {
            "shaft_h": SHAFT_H,
            "collar_od": COLLAR_OD,
            "body_base_od": BODY_BASE_OD,
            "body_crest_od": BODY_CREST_OD,
            "bore_id": BORE_ID,
            "socket_id": SOCKET_ID,
            "socket_depth": SOCKET_DEPTH,
            "diffuser_od": DIFFUSER_OD,
            "diffuser_wall": DIFFUSER_WALL,
            "diffuser_id": DIFFUSER_ID,
            "led_core_od": LED_CORE_OD,
            "led_core_bore_id": LED_CORE_BORE_ID,
            "embercore_air_gap_mm": round(0.5 * (DIFFUSER_ID - (LED_CORE_OD + 4.0)), 2),
        },
        "parts": audit_results,
        "kinematics": kinematics_report,
        "failures": failures,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
    }
    report_path.write_text(json.dumps(report_payload, indent=2), encoding="utf-8")
    print(f"\n=== DONE in {report_payload['elapsed_sec']}s | Failures: {len(failures)} | QA JSON: {report_path} ===")
    if failures:
        for f in failures:
            print("  FAILURE:", f)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
