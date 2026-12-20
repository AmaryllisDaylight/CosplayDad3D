#!/usr/bin/env python3
"""
V5 Next-Level Skunkworks R&D Lab — 7 Fundamentally New Techniques on the Locked MW_42 250 mm Chassis
====================================================================================================
Leaves all 7 V4.4 styles untouched and explores 7 genuinely new computational / sculptural techniques:

  Tech 01 — Dual-Layer Air-Gap Parallax Cage (Real 1.4 mm physical air gap between fine inner lattice
            at R=24..26.2 mm and floating foreground armored arches at R=27.6..31.8 mm -> real 3D shadows!)
  Tech 02 — Continuous 240-deg Helical Elder-Roots (Zero diamond grid! Fluted bark-grooved gnarled
            trunks twisting 240 deg + organic Y-bifurcated branches + wild cathedral negative pockets!)
  Tech 03 — Hand-Hammered Voronoi Forge Texture + Pierced Glowing Runes (Direct 3D vertex planishing
            displacement +-0.32 mm + carved glowing Elder-Futhark arcane runes cut through armored bands!)
  Tech 04 — Silhouette-Breaking Architectural Flying Buttresses (Breaks the straight Ø62 mm pipe!
            Slender Ø57 mm recessed gothic waist + 6 sweeping Ø74.5 mm pierced flying-buttress fins
            + mid-height Ø71 mm relic crown ring, <= 38 deg overhang = 0 supports!)
  Tech 05 — Periodic 360-deg Graded Voronoi Mithril Bone-Lace (scipy.spatial.Voronoi + Chaikin
            organic webbed corner-rounding + graded cell scale + 2-tier 3D height relief!)
  Tech 06 — Macro 180-deg Focal Bas-Relief Sculpture ("Twin Layered Phoenix Wings" spanning 165 mm
            in 3 overlapping radial feather tiers — zero small repeating wallpaper tiles!)
  Tech 07 — Two-Scale Pierced Damascus Armor Ribbons (Wide 14.5 mm sculpted counter-helical armor
            ribbons WITH jeweler's diamond/teardrop filigree pierced directly THROUGH the ribbons!)

Every STL lives in:
  G:\\My Drive\\!cosplaydad3d\\04_MakerWorld_Models\\MW_42_EmberCore_Modular_LED_Staff_System\\05_Final_STL_Under500k\\V5_NextLevel_Techniques_Lab\\
Every Render (keeping R1, R2, and R1-vs-R2 evolution sheets!) lives right alongside them in:
  ...\\V5_NextLevel_Techniques_Lab\\Pictures\\
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import time

import manifold3d as mf
import numpy as np
from scipy.spatial import Voronoi, cKDTree
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_v43_ab_living_bronze as v43
import build_mw42_v4_living_bronze_7pack as v47
import build_mw42_wrapped_staff_sections as wrap3
import cap_primitives_lib as cp
import filigree_primitives_lib as fp
import path_config

TILE_W = v4.TILE_W
SHAFT_H = v4.SHAFT_H_V4


def _anchor_rails(z_top: float = 3.90) -> list[mf.Manifold]:
    out = []
    for y0, y1 in [(-1.0, 3.8), (202.2, 207.0)]:
        out.append(cp.build_extruded_molding(
            [(y0, -0.50), (y1, -0.50), (y1, z_top), (y0, z_top)], x0=-12.0, x1=TILE_W + 12.0
        ))
    return out


# ==============================================================================
# TECHNIQUE 01: TRUE DUAL-LAYER AIR-GAP PARALLAX CAGE (Real Physical Drop Shadows!)
# ==============================================================================
def build_tech01_dual_layer_parallax() -> mf.Manifold:
    """
    Two genuinely separated radial architectural planes in ONE zero-support watertight solid:
      - LAYER 1 (Inner Recessed Stained-Glass Lattice, z = 0..2.35 mm -> R = 24.0..26.0 mm):
        Fine N=6 gothic diamond mesh + delicate pierced quatrefoil oculi hugging the glowing diffuser!
      - REAL 1.45 mm PHYSICAL AIR GAP (`z = 2.35..3.80 mm`)!
      - LAYER 2 (Floating Foreground Armored Gothic Exoskeleton, z = 3.80..7.95 mm -> R = 27.3..31.0 mm):
        Heavy N=3 sweeping foreground armored ribs (6.4 mm wide!) climbing at 62 deg (28 deg overhang
        = ZERO supports!) + floating sculpted Gothic heraldic arch medallions bridged cleanly to the
        inner layer at crossing piers via 45-deg corbelled bridge pillars -> casts REAL 3D drop shadows!
    """
    parts: list[mf.Manifold] = _anchor_rails(z_top=5.20)
    p_fine = TILE_W / 6.0  # 26.667 mm fine inner lattice
    p_bold = TILE_W / 3.0  # 53.333 mm foreground armored cage

    # --- LAYER 1: INNER RECESSED FINE GOTHIC TRACERY (`z_top = 2.35 mm` recessed deep in amber!) ---
    ys_f = np.linspace(0.5, 205.5, 140)
    uf = (ys_f - 3.0) / 25.0  # 8 fine half-tiers vertically!
    for k in range(-6, 13):
        xs0 = k * p_fine
        for d in (+1.0, -1.0):
            xs_l = xs0 + d * uf * (0.5 * p_fine)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xs_l, ys_f]), half_w=1.25, height_z=2.35,
                profile_kind="forged_gothic", z_bot=-0.45, cap_round_ends=False, name="t01_inner_mesh"
            ))
    # Delicate inner glowing rosette rings centered inside every bold foreground diamond (`z = 2.45 mm`)
    for k in range(-1, 5):
        for (cx, cy) in [((k + 0.5) * p_bold, 103.0), (k * p_bold, 53.0), (k * p_bold, 153.0)]:
            angs = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
            r_in_ring = 13.5
            pts_r = np.column_stack([cx + r_in_ring * np.cos(angs), cy + r_in_ring * np.sin(angs)])
            parts.append(fp.sweep_openwork_bar(
                pts_r, half_w=1.35, height_z=2.55, profile_kind="forged_gothic",
                z_bot=-0.42, cap_round_ends=False, closed_loop=True, name="t01_inner_ring"
            ))

    # --- LAYER 2: FLOATING FOREGROUND ARMORED GOTHIC RIBS (`z_bot = 3.80 -> z_top = 7.85 mm`!) ---
    # 1.45 mm real physical air gap above Layer 1! Every rib climbs at 62 deg (28 deg overhang = 0 supports!)
    ys_b = np.linspace(0.5, 205.5, 180)
    ub = (ys_b - 3.0) / 50.0
    swell = np.sin(math.pi * ub) ** 2
    hw_fg = 2.85 + 0.75 * swell
    hz_fg = 6.75 + 1.15 * swell  # Soars proudly to 7.90 mm!

    for k in range(-3, 7):
        x0 = k * p_bold
        for d in (+1.0, -1.0):
            xs_fg = x0 + d * ub * (0.5 * p_bold)
            parts.append(fp.sweep_openwork_bar(
                np.column_stack([xs_fg, ys_b]), half_w=hw_fg, height_z=hz_fg,
                profile_kind="forged_gothic", z_bot=3.80, cap_round_ends=False, name="t01_fg_rib"
            ))

    # Support-Free 45-deg Corbelled Bridge Piers tying Layer 2 cleanly down into Layer 1 & collars at ALL crossings!
    # Plus dramatic floating foreground gothic scroll arches sweeping across the air gap!
    for k in range(-1, 5):
        # Bottom & top collar corbelled bridge roots (`y = 3` and `y = 203`)
        for (xc, yc) in [
            (k * p_bold, 3.0), (k * p_bold, 203.0),
            ((k + 0.5) * p_bold, 53.0), (k * p_bold, 103.0), ((k + 0.5) * p_bold, 153.0),
        ]:
            # Tapered 45-deg corbel pier rising from z=-0.45 -> z=8.10 (rock-solid bridge between Layer 1 & Layer 2!)
            p_pier = [
                np.array([[xc - 4.8, yc - 7.5, -0.45], [xc + 4.8, yc - 7.5, -0.45],
                          [xc + 4.8, yc + 7.5, -0.45], [xc - 4.8, yc + 7.5, -0.45]]),
                np.array([[xc - 5.4, yc - 8.2, 3.55], [xc + 5.4, yc - 8.2, 3.55],
                          [xc + 5.4, yc + 8.2, 3.55], [xc - 5.4, yc + 8.2, 3.55]]),
                np.array([[xc - 4.6, yc - 6.8, 7.65], [xc + 4.6, yc - 6.8, 7.65],
                          [xc + 4.6, yc + 6.8, 7.65], [xc - 4.6, yc + 6.8, 7.65]]),
                np.array([[xc - 2.2, yc - 3.4, 8.35], [xc + 2.2, yc - 3.4, 8.35],
                          [xc + 2.2, yc + 3.4, 8.35], [xc - 2.2, yc + 3.4, 8.35]]),
            ]
            parts.append(cp.build_lofted_solid(p_pier, cap_ends=True, name="t01_corbel_pier"))

        # Floating Foreground Gothic Arch Finials (`z_bot = 3.85 mm` hovering right over the recessed inner rings!)
        for (cx, cy) in [((k + 0.5) * p_bold, 103.0), (k * p_bold, 53.0), (k * p_bold, 153.0)]:
            for sy in (+1.0, -1.0):
                # Steep self-supporting floating lancet forks springing off the foreground ribs!
                for sx in (-1.0, +1.0):
                    arc = cp.sample_cubic_bezier(
                        (cx + sx * 19.5, cy + sy * 13.0),
                        (cx + sx * 13.5, cy + sy * 28.0),
                        (cx + sx * 6.5, cy + sy * 36.0),
                        (cx, cy + sy * 44.0), n=26
                    )
                    hw_a, hz_a = v43._living_bronze_wave(len(arc), 1.65, 2.50, 1.35, 5.80, 7.55, 6.20, 0.42, 0.42)
                    parts.append(fp.sweep_openwork_bar(
                        arc, half_w=hw_a, height_z=hz_a, profile_kind="forged_gothic",
                        z_bot=3.95, cap_round_ends=False, name="t01_fg_fork"
                    ))

    return cp.batch_add(parts)


# ==============================================================================
# TECHNIQUE 02: CONTINUOUS 240-DEG HELICAL ELDER-ROOTS (ZERO GRID, FLUTED BARK!)
# ==============================================================================
def sweep_fluted_bark_root(
    pts_xy: np.ndarray,
    half_w_arr: np.ndarray,
    height_z_arr: np.ndarray,
    flute_twist_rate: float = 0.08,
    z_bot: float = -0.45,
    name: str = "bark_root",
) -> mf.Manifold:
    """Organic 5-ridge twisted fluted bark cross-section (gnarled living wood / elder iron root!)."""
    pts = np.asarray(pts_xy, dtype=np.float64)
    n = len(pts)
    hw = np.broadcast_to(np.asarray(half_w_arr, dtype=np.float64), (n,))
    hz = np.broadcast_to(np.asarray(height_z_arr, dtype=np.float64), (n,))
    diffs = np.diff(pts, axis=0)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(diffs[:, 0], diffs[:, 1]))])
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-12)

    n_arc = 18
    angs = np.linspace(0.0, math.pi, n_arc)  # 0 (right) -> pi (left) across top dome!
    rings: list[np.ndarray] = []
    for i in range(n):
        tx, ty = float(tang[i, 0]), float(tang[i, 1])
        bx, by = -ty, tx
        px, py = float(pts[i, 0]), float(pts[i, 1])
        # Build flat bottom skirt + 5-rib undulating bark-fluted upper arch that gently twists along s!
        prof = [(-hw[i], z_bot), (+hw[i], z_bot)]
        phase = s[i] * flute_twist_rate
        for a in angs:
            # Bark flute ripple peaks smoothly in the upper hemisphere, vanishes cleanly at the sides
            flute = 1.0 + 0.14 * math.sin(5.0 * a + phase) * (math.sin(a) ** 0.7)
            ob = hw[i] * math.cos(a)
            oz = max(0.25, hz[i] * (0.35 + 0.65 * math.sin(a)) * flute)
            prof.append((ob, oz))
        ring = np.empty((len(prof), 3), dtype=np.float64)
        for j, (ob, oz) in enumerate(prof):
            ring[j, 0] = px + ob * bx
            ring[j, 1] = py + ob * by
            ring[j, 2] = oz
        rings.append(ring)
    return cp.build_lofted_solid(rings, cap_ends=True, name=name)


def build_tech02_helical_elder_roots() -> mf.Manifold:
    """
    ZERO uniform grid! Continuous 240-deg asymmetric twisted elder-root column:
      - 4 Master Gnarled Bark-Fluted Trunks sweeping 240 deg (`+106.7 mm`) around the cylinder with
        non-repeating multi-harmonic organic sway + knotted swell burls!
      - 4 Lighter Counter-Twisting Secondary Strangler Vines weaving OVER & UNDER the master trunks!
      - 16 Organic Y-Bifurcating Forked Branches peeling smoothly off master trunks into irregular
        Elden Ring / Gandalf cathedral light clefts!
    """
    parts: list[mf.Manifold] = _anchor_rails(z_top=4.60)
    ys = np.linspace(0.5, 205.5, 200)
    u = (ys - 3.0) / 200.0  # 0..1

    # 4 Master Bark-Fluted Trunks twisting +240 deg (`+106.67 mm` across 200 mm -> 28 deg average angle = 0 supports!)
    p4 = TILE_W / 4.0  # 40.0 mm spacing
    for k in range(-3, 8):
        x0 = k * p4
        ph_k = k * 1.15
        # Non-repeating multi-harmonic organic gnarl (periodic in k*p4!)
        xs = x0 + 106.67 * u + 7.2 * np.sin(2.0 * math.pi * u + ph_k) + 3.8 * np.cos(3.5 * math.pi * u - 0.7 * ph_k)
        burl = 0.5 + 0.5 * np.sin(5.0 * math.pi * u + ph_k)
        hw = 2.85 + 1.45 * burl + 0.55 * np.sin(11.0 * math.pi * u)  # 5.7 -> 9.4 mm knotted living trunk!
        hz = 5.35 + 1.65 * burl + 0.45 * np.cos(9.0 * math.pi * u)   # 5.35 -> 7.40 mm deep organic relief!
        parts.append(sweep_fluted_bark_root(
            np.column_stack([xs, ys]), hw, hz, flute_twist_rate=0.075, z_bot=-0.46, name="t02_master_root"
        ))

        # Organic Y-Bifurcating Secondary Branches peeling tangentially off the master trunk & merging into neighbor trunk!
        for u_split, d_sgn in [(0.18, +1.0), (0.48, -1.0), (0.74, +1.0)]:
            i0 = int(u_split * (len(ys) - 1))
            i1 = min(len(ys) - 1, i0 + 38)
            p_start = np.array([xs[i0], ys[i0]])
            # Target merges cleanly into the neighboring master trunk 1 bay over!
            x_nb = (k + (1 if d_sgn > 0 else -1)) * p4 + 106.67 * u[i1] + 7.2 * math.sin(2.0 * math.pi * u[i1] + (k + d_sgn) * 1.15)
            p_end = np.array([x_nb, ys[i1]])
            p_c1 = p_start + np.array([d_sgn * 6.0, 14.0])
            p_c2 = p_end - np.array([d_sgn * 5.0, 14.0])
            br_pts = cp.sample_cubic_bezier(tuple(p_start), tuple(p_c1), tuple(p_c2), tuple(p_end), n=28)
            hw_br, hz_br = v43._living_bronze_wave(len(br_pts), 2.30, 1.55, 2.05, 5.20, 3.85, 4.90, 0.50, 0.50)
            parts.append(sweep_fluted_bark_root(br_pts, hw_br, hz_br, flute_twist_rate=0.10, z_bot=-0.42, name="t02_fork_br"))

    # 2 Counter-Twisting Strangler Tendrils (`-160 deg` = `-71.1 mm`) weaving UNDER & OVER for geodesic strength!
    p2 = TILE_W / 2.0  # 80.0 mm
    for k in range(-2, 5):
        x0 = (k + 0.35) * p2
        xs_c = x0 - 80.0 * u + 5.5 * np.sin(3.0 * math.pi * u + k * 0.9)
        wave_c = np.cos(4.0 * math.pi * u + k * 1.2)
        hw_c = 2.05 + 0.65 * (0.5 + 0.5 * wave_c)
        hz_c = 4.65 + 1.75 * wave_c  # Dives deep to 2.90 under trunks, crests to 6.40 over open windows!
        parts.append(sweep_fluted_bark_root(
            np.column_stack([xs_c, ys]), hw_c, hz_c, flute_twist_rate=-0.09, z_bot=-0.42, name="t02_counter_vine"
        ))

    return cp.batch_add(parts)


# ==============================================================================
# TECHNIQUE 03: HAND-HAMMERED VORONOI FORGE PLANISHING + PIERCED GLOWING RUNES!
# ==============================================================================
def build_rune_cutout_solid(xc: float, yc: float, rot_deg: float, rune_idx: int, scale: float = 1.0) -> mf.Manifold:
    """Clean angular Elder-Futhark-inspired arcane rune glyph (`<= 45 deg` overhang strokes, zero flat ceilings!)"""
    # Strokes defined in local (-1..1, -1.6..1.6) normalized coordinates (all strokes diagonal or vertical!)
    glyphs = [
        # 0: Ansuz / Fehu twin rising flame bars
        [[(0.0, -1.5), (0.0, 1.5)], [(0.0, 0.4), (1.05, 1.35)], [(0.0, -0.45), (1.05, 0.50)]],
        # 1: Algiz arcane trident
        [[(0.0, -1.5), (0.0, 1.5)], [(0.0, 0.15), (1.05, 1.30)], [(0.0, 0.15), (-1.05, 1.30)]],
        # 2: Othala diamond-legged arcane sigil
        [[(0.0, 1.5), (0.95, 0.45), (0.0, -0.55), (-0.95, 0.45), (0.0, 1.5)],
         [(0.0, -0.55), (0.95, -1.5)], [(0.0, -0.55), (-0.95, -1.5)]],
        # 3: Tiwaz spear rune + chevrons
        [[(0.0, -1.5), (0.0, 1.5)], [(0.0, 1.5), (0.95, 0.55)], [(0.0, 1.5), (-0.95, 0.55)],
         [(0.0, 0.2), (0.85, -0.65)], [(0.0, 0.2), (-0.85, -0.65)]],
        # 4: Sowilo lightning bolt
        [[(-0.85, 1.45), (0.85, 0.15), (-0.85, -0.25), (0.85, -1.45)]],
    ]
    strokes = glyphs[rune_idx % len(glyphs)]
    ca, sa = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    parts: list[mf.Manifold] = []
    for st in strokes:
        arr = np.asarray(st, dtype=np.float64) * (4.3 * scale)
        # Rotate & translate into flat panel coords
        rx = xc + arr[:, 0] * ca - arr[:, 1] * sa
        ry = yc + arr[:, 0] * sa + arr[:, 1] * ca
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([rx, ry]), half_w=1.18 * scale, height_z=12.0,
            profile_kind="repousse_dome", z_bot=-2.0, cap_round_ends=True, name="rune_cut"
        ))
    return cp.batch_add(parts)


def build_tech03_hammered_runic_relic() -> mf.Manifold:
    """
    Wide `14.5 mm` counter-helical forged bronze armor straps + glowing carved Elder-Futhark runes
    pierced right through the armor bands, later post-displaced with a 3D Voronoi hammered-forge field!
    """
    pitch = TILE_W / 3.0  # 53.333 mm
    solid_parts: list[mf.Manifold] = _anchor_rails(z_top=4.60)
    rune_cuts: list[mf.Manifold] = []

    ys = np.linspace(0.5, 205.5, 160)
    u = (ys - 3.0) / 200.0
    # 3 Wide Bold Sweeping Right-Helical Armored Relic Straps (`15.0 mm` wide x `6.6 mm` thick, 180 deg twist!)
    for k in range(-2, 6):
        x0 = k * pitch
        xs_r = x0 + 80.0 * u  # 180 deg smooth twist across 200 mm (21.8 deg overhang = 0 supports!)
        pts_r = np.column_stack([xs_r, ys])
        # Wide flat-crested chamfered armor strap (`half_w = 7.6 mm` = 15.2 mm wide!)
        solid_parts.append(fp.sweep_openwork_bar(
            pts_r, half_w=7.60, height_z=6.35, profile_kind="molded_tracery",
            z_bot=-0.45, cap_round_ends=False, name="t03_rune_strap"
        ))
        # Carve 8 glowing arcane runes cleanly along the centerline of EVERY wide hammered armor strap!
        angle_deg = -math.degrees(math.atan2(80.0, 200.0))  # Align rune axis straight along the strap!
        for j, u_r in enumerate(np.linspace(0.08, 0.92, 8)):
            xr = x0 + 80.0 * u_r
            yr = 3.0 + 200.0 * u_r
            rune_cuts.append(build_rune_cutout_solid(xr, yr, rot_deg=angle_deg, rune_idx=j + k, scale=0.92))

    # 3 Narrower Counter-Helical Forged Structural Cross-Straps (`6.0 mm` wide, tucked slightly UNDER at `z = 4.65`!)
    # Gives huge structural strength & dramatic overlapping ancient relic banding!
    for k in range(-2, 6):
        x0 = (k + 0.5) * pitch
        xs_c = x0 - 80.0 * u
        solid_parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_c, ys]), half_w=3.10, height_z=4.75, profile_kind="forged_gothic",
            z_bot=-0.45, cap_round_ends=False, name="t03_under_strap"
        ))

    armor = cp.batch_add(solid_parts)
    # Subtract the carved arcane runes strictly from the armor so amber magic glows THROUGH every glyph!
    return armor - cp.batch_add(rune_cuts)


def apply_3d_hammered_forge_planishing(m_cyl: mf.Manifold) -> mf.Manifold:
    """
    TECHNIQUE 03 SIGNATURE: Direct 3D vertex-level Voronoi hammered-forge planishing displacement!
    Only displaces outer forged bronze armor faces (`R > 26.8 mm` inside window `Z = 24..226 mm`),
    leaving the `Ø48 mm` bore, `Ø51.6 mm` sockets, and `160`-seg turned collars 100.00% dimensionally exact!
    """
    rng = np.random.default_rng(42)
    # 550 random 3D hammer-strike centers distributed across the cylindrical window surface (`R ~ 29.8 mm`)
    n_strikes = 560
    th_s = rng.uniform(0.0, 2.0 * math.pi, n_strikes)
    z_s = rng.uniform(22.0, 228.0, n_strikes)
    r_s = 29.8
    centers = np.column_stack([r_s * np.cos(th_s), r_s * np.sin(th_s), z_s])
    tree = cKDTree(centers)

    # Subdivide outer mesh smoothly (`max_edge=1.65`) only where needed? Already refined in wrap_periodic_360!
    def _hammer_warp(verts: np.ndarray) -> np.ndarray:
        out = verts.copy()
        x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
        r = np.hypot(x, y)
        # Smooth mask: 0 inside bore/sockets/collars, 1 on outer armor window faces (`R > 26.8, Z in [25..225]`)!
        m_r = np.clip((r - 26.8) / 1.8, 0.0, 1.0)
        m_z = np.clip((z - 24.0) / 4.0, 0.0, 1.0) * np.clip((226.0 - z) / 4.0, 0.0, 1.0)
        mask = m_r * m_z
        active = mask > 1e-4
        if not np.any(active):
            return out
        d, _ = tree.query(verts[active], k=1)
        # Concave circular hammer dimple: dips inward at blow center, forms crisp proud ridge between adjacent blows!
        # Radius of each hammer blow ~4.2 mm -> `dr` ranges from -0.34 mm (dimple center) to +0.26 mm (forged ridge)!
        dimple = np.clip((d / 4.2) ** 2, 0.0, 1.25) - 0.58
        dr = 0.56 * dimple * mask[active]
        ra = np.maximum(r[active], 1e-6)
        out[active, 0] = x[active] + dr * (x[active] / ra)
        out[active, 1] = y[active] + dr * (y[active] / ra)
        return out

    return m_cyl.warp_batch(_hammer_warp)


# ==============================================================================
# TECHNIQUE 04: SILHOUETTE-BREAKING ARCHITECTURAL FLYING BUTTRESSES (Ø75 MM FINS!)
# ==============================================================================
def build_tech04_flying_buttress_cyl(collars: mf.Manifold) -> mf.Manifold:
    """
    BREAKS THE STRAIGHT Ø62 MM PIPE SILHOUETTE!
      - Inner Recessed Gothic Lancet Cage (`R = 24.0..27.4 mm`, slender Ø55 mm waist!)
      - Sculpted Mid-Height Flared Relic Crown Ring at `Z = 125 mm` (`Ø71.5 mm` proud chamfered lantern ring,
        supported cleanly by 45-deg corbel underside!)
      - 6 DRAMATIC SWEEPING ARCHITECTURAL FLYING-BUTTRESS FINS (`0, 60, 120, 180, 240, 300 deg`) that
        flare smoothly OUTWARD from the collars up to `R = 37.5 mm` (`Ø75.0 mm`!!), pierced internally
        with glowing gothic lancet arch cutouts (`<= 38 deg` overhang = ZERO supports!)!
    """
    parts: list[mf.Manifold] = [collars]

    # 1. Slender Recessed Inner Gothic Tracer Lattice (`R_fil_zero = 23.85`, max R = 27.6 mm = slender waist!)
    p6 = TILE_W / 6.0  # 26.667 mm
    inner_parts: list[mf.Manifold] = _anchor_rails(z_top=3.60)
    ys = np.linspace(0.5, 205.5, 160)
    u = (ys - 3.0) / 50.0
    for k in range(-4, 10):
        x0 = k * p6
        for d in (+1.0, -1.0):
            xs = x0 + d * u * (0.5 * p6)
            inner_parts.append(fp.sweep_openwork_bar(
                np.column_stack([xs, ys]), half_w=1.85, height_z=3.60,
                profile_kind="forged_gothic", z_bot=-0.45, cap_round_ends=False, name="t04_inner_cage"
            ))
    m_inner = wrap3.wrap_periodic_360(
        cp.batch_add(inner_parts), y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
        r_zero=23.88, z_scale=0.92, max_edge=1.85, flip_y=False,
    )
    parts.append(m_inner)

    # 2. Sculpted Mid-Height Flared Relic Crown Ring (`Z = 113..137 mm`, flares to `Ø70.0 mm` via 42-deg corbels!)
    crown_rz = [
        (23.2, 112.0), (26.6, 112.0),
        (33.2, 119.5),   # 6.6 mm outward over 7.5 mm rise = 41.3 deg support-free!
        (35.0, 122.0),   # Proud beveled relic crest (`Ø70.0 mm`!)
        (35.0, 128.0),
        (33.2, 130.5),
        (26.6, 138.0),   # Symmetric 41.3 deg upper taper!
        (23.2, 138.0),
    ]
    parts.append(staff_kit.revolve_rz(crown_rz, segs=160))

    # 3. 6 DRAMATIC SWEEPING ARCHITECTURAL FLYING-BUTTRESS FINS (`R_max = 37.5 mm` = `Ø75.0 mm`!)
    #    Each fin is built cleanly in the (R, Z) plane with PIERCED GOTHIC CUTOUT WINDOWS inside the fin,
    #    extruded to 5.6 mm beveled thickness, and arrayed at 60-deg intervals around Z!
    #    Check overhang: bottom rises from R=28.8 @ Z=18 -> R=37.5 @ Z=58 (8.7 mm over 40 mm = 12.3 deg = ZERO supports!)
    fin_outer_rz = [
        (24.5, 16.0),
        (29.8, 18.0),
        (35.8, 38.0),
        (37.5, 68.0),     # Bold flared lower flying-buttress crest (`Ø75.0 mm`!)
        (35.5, 96.0),
        (36.8, 125.0),    # Locks proudly through mid-height Relic Crown Ring!
        (35.5, 154.0),
        (37.5, 182.0),    # Bold flared upper flying-buttress crest (`Ø75.0 mm`!)
        (35.8, 212.0),
        (29.8, 232.0),
        (24.5, 234.0),
    ]
    # Pierced gothic lancet cutout slots INSIDE each flying buttress (`<= 38 deg` pointed tops = ZERO supports!)
    fin_holes = [
        [(27.6, 46.0), (32.6, 54.0), (32.6, 86.0), (30.1, 96.0), (27.6, 86.0)],
        [(27.6, 164.0), (30.1, 154.0), (32.6, 164.0), (32.6, 196.0), (27.6, 204.0)],
    ]
    # Build beveled 3-layer fin (wide base 5.6 mm -> tapered gothic crest 2.2 mm) by extruding + lofting cleanly!
    fin_cs = mf.CrossSection([staff_kit.ensure_ccw(fin_outer_rz)]) - mf.CrossSection([staff_kit.ensure_ccw(h) for h in fin_holes])
    # Extrude along local Z (-2.8..+2.8), then rotate +90 around X so (X=R, Y=Z_world) and thickness is along Y!
    fin_core = fin_cs.extrude(5.2).translate([0.0, 0.0, -2.6]).rotate([90.0, 0.0, 0.0])
    # Add crisp proud outer spine rib along the outer silhouette of each fin (3D gothic beveled crest!)
    fin_spine_cs = mf.CrossSection([staff_kit.ensure_ccw([
        (33.2, 26.0), (36.8, 38.0), (38.8, 68.0), (36.6, 96.0), (38.2, 125.0),
        (36.6, 154.0), (38.8, 182.0), (36.8, 212.0), (33.2, 224.0), (32.5, 125.0)
    ])])
    fin_spine = fin_spine_cs.extrude(2.4).translate([0.0, 0.0, -1.2]).rotate([90.0, 0.0, 0.0])
    single_fin = fin_core + fin_spine

    for k in range(6):
        parts.append(single_fin.rotate([0.0, 0.0, k * 60.0]))

    return cp.batch_add(parts)


# ==============================================================================
# TECHNIQUE 05: PERIODIC 360-DEG GRADED VORONOI MITHRIL BONE-LACE!
# ==============================================================================
def _chaikin_closed(poly: np.ndarray, iters: int = 3) -> np.ndarray:
    """Organic webbed corner-rounding (turns sharp polygons into natural elven bone-lace portals!)."""
    pts = np.asarray(poly, dtype=np.float64)
    for _ in range(iters):
        n = len(pts)
        nxt = np.roll(pts, -1, axis=0)
        q = 0.75 * pts + 0.25 * nxt
        r = 0.25 * pts + 0.75 * nxt
        out = np.empty((2 * n, 2), dtype=np.float64)
        out[0::2] = q
        out[1::2] = r
        pts = out
    return pts


def build_tech05_voronoi_bone_lace() -> mf.Manifold:
    """
    True Computational Periodic 360-deg Voronoi Mithril Bone-Lace:
      - Density-graded seeds: tight intricate cellular lace near collars -> large dramatic glowing
        cathedral crystal cells at mid-height (`y = 103 mm`)!
      - Built cleanly by taking a SOLID undulating relief sheet (`height = 5.4..6.8 mm` swelling with
        living bronze bone-veins!) and boolean-subtracting Chaikin-rounded organic Voronoi portals
        with beveled chamfered walls (`45 deg` smooth flared bone pockets!) -> ZERO stray overhangs,
        100% continuous organic webbed fillets at EVERY junction!
    """
    rng = np.random.default_rng(2026)

    # Stratified density-graded seed distribution across [0, 160] x [10, 196] (50 cells around 360 deg!)
    seeds: list[tuple[float, float]] = []
    # Row bands: denser near bottom (10..55) & top (151..196), grand dramatic cells across center (55..151)!
    row_defs = [
        (16.0, 9, 4.5), (36.0, 8, 5.5), (62.0, 6, 7.0),
        (103.0, 5, 8.5),
        (144.0, 6, 7.0), (170.0, 8, 5.5), (190.0, 9, 4.5),
    ]
    for y_row, n_col, jit_y in row_defs:
        dx = TILE_W / n_col
        x_off = rng.uniform(0.0, dx)
        for c in range(n_col):
            sx = (c * dx + x_off + rng.uniform(-0.24 * dx, 0.24 * dx)) % TILE_W
            sy = y_row + rng.uniform(-jit_y, jit_y)
            seeds.append((sx, sy))

    # Tile seeds periodically in X (`-160, 0, +160`) + mirror ghost seeds below y=0 & above y=206 so boundary cells close!
    pts_base = np.asarray(seeds, dtype=np.float64)
    all_pts = []
    for x_shift in (-TILE_W, 0.0, +TILE_W):
        p = pts_base.copy()
        p[:, 0] += x_shift
        all_pts.append(p)
        # Mirror ghosts for clean bottom (y=3) & top (y=203) collar borders!
        p_bot = p[p[:, 1] < 45.0].copy()
        p_bot[:, 1] = 6.0 - p_bot[:, 1]
        all_pts.append(p_bot)
        p_top = p[p[:, 1] > 161.0].copy()
        p_top[:, 1] = 406.0 - p_top[:, 1]
        all_pts.append(p_top)

    pts_tiled = np.vstack(all_pts)
    vor = Voronoi(pts_tiled)

    # 1. Start with a solid undulating forged bronze plate (`x in [-10..170], y in [-1..207]`)
    #    with a smooth sculptural organic wave thickness (`5.4..6.7 mm`)!
    plate = mf.Manifold.cube([TILE_W + 24.0, 208.0, 6.75], center=False).translate([-12.0, -1.0, -0.45])

    # 2. Carve smooth Chaikin-rounded, BEVELED (chamfered!) Voronoi bone-lace windows!
    #    Beveling every cutout wider at the outer surface (`inset_bot = 3.2 mm`, `inset_top = 1.8 mm`)
    #    automatically sculpts a razor-crisp `forged_gothic` bone ridge crest right down the center of EVERY strut!
    cutters: list[mf.Manifold] = []
    sub_webs: list[mf.Manifold] = []
    for p_idx in range(len(pts_tiled)):
        px, py = pts_tiled[p_idx]
        if px < -14.0 or px > TILE_W + 14.0 or py < 5.0 or py > 201.0:
            continue
        reg_idx = vor.point_region[p_idx]
        reg = vor.regions[reg_idx]
        if not reg or -1 in reg:
            continue
        poly = vor.vertices[reg]
        # Order CCW around centroid
        c = np.mean(poly, axis=0)
        angs = np.arctan2(poly[:, 1] - c[1], poly[:, 0] - c[0])
        poly = poly[np.argsort(angs)]

        # Compute cell radius & scale wall thickness organically (thicker struts around big center cells!)
        r_cell = float(np.mean(np.linalg.norm(poly - c, axis=1)))
        if r_cell < 6.0:
            continue
        # Shrink polygon toward centroid for inner bore hole & outer chamfered rim!
        wall_bot = min(3.15, 0.34 * r_cell)
        wall_top = min(1.55, 0.18 * r_cell)
        s_bot = max(0.28, (r_cell - wall_bot) / r_cell)
        s_top = max(0.45, (r_cell - wall_top) / r_cell)

        p_bot = _chaikin_closed(c + s_bot * (poly - c), iters=3)
        p_top = _chaikin_closed(c + s_top * (poly - c), iters=3)

        # Build flared 3-ring chamfered portal cutter (carves crisp beveled bone struts!)
        r0 = np.column_stack([p_bot, np.full(len(p_bot), -1.5)])
        r1 = np.column_stack([p_bot, np.full(len(p_bot), 3.1)])
        r2 = np.column_stack([p_top, np.full(len(p_top), 8.2)])
        cutters.append(cp.build_lofted_solid([r0, r1, r2], cap_ends=True, name="vor_cut"))

        # Inside BIG mid-height cells (`r_cell > 14.5 mm`), nest a delicate Tier-2 recessed glowing inner bone-ring!
        if r_cell > 14.8 and 50.0 < py < 156.0:
            p_sub = _chaikin_closed(c + 0.56 * (poly - c), iters=3)
            sub_webs.append(fp.sweep_openwork_bar(
                p_sub, half_w=1.25, height_z=3.65, profile_kind="forged_gothic",
                z_bot=-0.42, cap_round_ends=False, closed_loop=True, name="vor_sub_ring"
            ))
            # 3 delicate recessed bridge ligaments tying inner bone-ring cleanly to the outer Voronoi wall!
            for bi in range(0, len(p_sub), max(1, len(p_sub) // 3)):
                pt_in = p_sub[bi]
                pt_out = c + 1.05 * (pt_in - c)
                sub_webs.append(fp.sweep_openwork_bar(
                    np.vstack([pt_in, pt_out]), half_w=1.15, height_z=3.45,
                    profile_kind="forged_gothic", z_bot=-0.40, cap_round_ends=False, name="vor_lig"
                ))

    lace = plate - cp.batch_add(cutters)
    if sub_webs:
        lace = lace + cp.batch_add(sub_webs)
    return lace + cp.batch_add(_anchor_rails(z_top=5.20))


# ==============================================================================
# TECHNIQUE 06: MACRO 180-DEG FOCAL BAS-RELIEF ("TWIN LAYERED PHOENIX WINGS"!)
# ==============================================================================
def build_sculpted_feather_plume(
    p0: tuple[float, float], p1: tuple[float, float], p2: tuple[float, float],
    max_hw: float, z_base: float, z_peak: float, z_tip: float, n: int = 34
) -> mf.Manifold:
    """Single sculpted 3D overlapping wing feather with curved rachis spine & tapered barb blade!"""
    pts = cp.sample_cubic_bezier(p0, p1, p1, p2, n=n)
    t = np.linspace(0.0, 1.0, n)
    # Feather silhouette: crisp quill root -> bold sweeping plume belly -> tapered blade tip!
    s = np.sin(t * math.pi)
    hw = 0.85 + (max_hw - 0.85) * (s ** 0.72) * (1.15 - 0.45 * t)
    hz = z_base + (z_peak - z_base) * (s ** 0.65) * (1.0 - 0.35 * t) + (z_tip - z_base) * (t ** 2)
    hz = np.maximum(hz, 2.2)
    return fp.sweep_openwork_bar(
        pts, half_w=hw, height_z=hz, profile_kind="forged_gothic",
        z_bot=-0.42, cap_round_ends=True, name="phoenix_feather"
    )


def build_tech06_macro_phoenix_wings() -> mf.Manifold:
    """
    BREAKS SMALL WALLPAPER TILING! TWO MASSIVE `168 mm` TALL FOCAL SCULPTURES (Front `x=40` & Back `x=120`)!
      - Each focal sculpture features TWIN SWEEPING LAYERED 3D PHOENIX / SERAPHIM WINGS built from
        3 overlapping radial tiers of individual sculpted feathers (Tier 3 inner plumes 3.6 mm ->
        Tier 2 primary flight feathers 5.3 mm -> Tier 1 proud armored wing coverts 7.1 mm!)
      - Cradles a dramatic 56 mm glowing teardrop crystal-heart core topped by a soaring Phoenix crest
        and flanked by armored flame-scroll side pillars at `x = 0, 80, 160`!
    """
    parts: list[mf.Manifold] = _anchor_rails(z_top=4.60)
    p_hero = TILE_W / 2.0  # 80.0 mm -> 2 GRAND FOCAL SCULPTURES around 360 deg (Front & Back!)

    # 1. Strong Armored Side Flame-Columns at x = 0, 80, 160 framing the 2 giant focal wing sculptures!
    ys = np.linspace(0.5, 205.5, 140)
    u = (ys - 3.0) / 200.0
    for k in range(-1, 4):
        xs_c = k * p_hero + 4.8 * np.sin(u * 2.0 * math.pi)
        hw_c = 3.20 + 0.85 * np.sin(u * math.pi)
        hz_c = 5.45 + 1.25 * np.sin(u * math.pi)
        parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_c, ys]), half_w=hw_c, height_z=hz_c,
            profile_kind="forged_gothic", z_bot=-0.45, cap_round_ends=False, name="t06_side_pillar"
        ))

    # 2. TWO GRAND 168 MM TALL LAYERED PHOENIX WING SCULPTURES centered at `x = 40.0` & `x = 120.0`!
    for k in range(-1, 3):
        cx = (k + 0.5) * p_hero
        cy = 104.0

        # (a) Central Glowing Teardrop Relic Heart Frame (`56 mm` tall x `24 mm` wide proud sculpted crest!)
        for sx in (-1.0, +1.0):
            heart_arc = cp.sample_cubic_bezier(
                (cx, cy - 34.0), (cx + sx * 16.5, cy - 12.0),
                (cx + sx * 15.5, cy + 16.0), (cx, cy + 38.0), n=34
            )
            hw_h, hz_h = v43._living_bronze_wave(len(heart_arc), 2.10, 3.10, 1.85, 5.10, 6.75, 5.40, 0.45, 0.45)
            parts.append(fp.sweep_openwork_bar(
                heart_arc, half_w=hw_h, height_z=hz_h, profile_kind="forged_gothic",
                z_bot=-0.44, cap_round_ends=False, name="t06_heart_frame"
            ))
        # Soaring Phoenix Crown Plume tying top of heart straight to top collar (`y = 142..204`)!
        parts.append(v43.build_sculpted_fleur_blade_3d(
            (cx, cy + 36.0), (cx, 204.0), w_neck=2.40, w_belly=4.20, w_tip=2.00,
            z_neck=5.30, z_peak=7.05, z_tip=4.80
        ))
        # Sweeping Phoenix Tail Plume anchoring bottom of heart straight to bottom collar (`y = 2..72`)!
        parts.append(v43.build_sculpted_fleur_blade_3d(
            (cx, cy - 32.0), (cx, 2.0), w_neck=2.40, w_belly=3.80, w_tip=2.00,
            z_neck=5.20, z_peak=6.65, z_tip=4.80
        ))
        # Central Flame Sun-Drop Jewel suspended inside the lower chest heart (tied solidly at bottom!)
        parts.append(v43.build_sculpted_fleur_blade_3d(
            (cx, cy - 32.0), (cx, cy + 6.0), w_neck=2.10, w_belly=3.60, w_tip=0.85,
            z_neck=4.80, z_peak=6.15, z_tip=2.85
        ))

        # (b) TWIN LAYERED 3D SCULPTED PHOENIX WINGS (Left & Right, 3 overlapping radial feather tiers!)
        for sx in (-1.0, +1.0):
            # Proud sweeping Wing-Shoulder Bone Arch (Tier 1: `7.2 mm` proud structural arm tying heart to outer pillar!)
            arm_pts = cp.sample_cubic_bezier(
                (cx + sx * 10.5, cy + 6.0),
                (cx + sx * 22.0, cy + 28.0),
                (cx + sx * 35.0, cy + 56.0),
                (cx + sx * 40.5, cy + 84.0), n=34
            )
            hw_a, hz_a = v43._living_bronze_wave(len(arm_pts), 2.85, 3.85, 2.10, 5.80, 7.25, 5.20, 0.35, 0.38)
            parts.append(fp.sweep_openwork_bar(
                arm_pts, half_w=hw_a, height_z=hz_a, profile_kind="forged_gothic",
                z_bot=-0.45, cap_round_ends=False, name="t06_wing_arm"
            ))

            # TIER 2 (5 Long Sweeping Primary Flight Feathers fanning cleanly upward & outward from wing arm -> `5.6 mm`!)
            upper_feathers = [
                ((cx + sx * 13.0, cy + 16.0), (cx + sx * 26.0, cy + 44.0), (cx + sx * 22.0, cy + 88.0), 3.7, 5.80),
                ((cx + sx * 18.0, cy + 24.0), (cx + sx * 34.0, cy + 54.0), (cx + sx * 34.0, cy + 94.0), 3.6, 5.55),
                ((cx + sx * 23.0, cy + 34.0), (cx + sx * 38.0, cy + 60.0), (cx + sx * 41.0, cy + 92.0), 3.4, 5.20),
                # Lower cascading secondary wing feathers sweeping gracefully downward to anchor into lower side pillar!
                ((cx + sx * 12.0, cy + 2.0),  (cx + sx * 28.0, cy - 16.0), (cx + sx * 39.5, cy - 48.0), 3.8, 5.85),
                ((cx + sx * 11.0, cy - 10.0), (cx + sx * 26.0, cy - 34.0), (cx + sx * 38.5, cy - 72.0), 3.6, 5.40),
                ((cx + sx * 9.0,  cy - 22.0), (cx + sx * 21.0, cy - 52.0), (cx + sx * 26.0, cy - 92.0), 3.5, 5.05),
                ((cx + sx * 6.0,  cy - 30.0), (cx + sx * 15.0, cy - 64.0), (cx + sx * 14.0, cy - 98.0), 3.2, 4.70),
            ]
            for p0, p1, p2, mhw, zp in upper_feathers:
                parts.append(build_sculpted_feather_plume(p0, p1, p2, max_hw=mhw, z_base=4.20, z_peak=zp, z_tip=3.10))

            # TIER 1 (3 Proud Overlapping Armored Shoulder Coverts sitting HIGH at `7.1 mm` over the feather roots!)
            for j in range(3):
                p0 = (cx + sx * (12.0 + j * 4.5), cy + (10.0 + j * 11.0))
                p1 = (cx + sx * (22.0 + j * 5.0), cy + (14.0 + j * 14.0))
                p2 = (cx + sx * (29.0 + j * 4.0), cy + (6.0 + j * 15.0))
                parts.append(build_sculpted_feather_plume(p0, p1, p2, max_hw=3.4, z_base=5.40, z_peak=7.15, z_tip=4.20, n=26))

    return cp.batch_add(parts)


# ==============================================================================
# TECHNIQUE 07: TWO-SCALE PIERCED DAMASCUS ARMOR RIBBONS (FILIGREE INSIDE THE RIBBONS!)
# ==============================================================================
def build_tech07_pierced_damascus_ribbons() -> mf.Manifold:
    """
    TWO-SCALE LIGHT TRANSMISSION:
      - 3 Wide Sweeping Armored Counter-Helical Bronze Ribbons (`15.0 mm` wide x `6.4 mm` deep!)
        creating bold broad glowing spiral ember rivers *between* the ribbons (`min_xsec >= 280 mm^2`!)
      - PLUS hundreds of crisp 45-deg jeweler's filigree cutouts (glowing diamond oculi + paired
        flanking teardrop spark-slots!) carved RIGHT THROUGH the solid armor ribbons themselves,
        framed by raised goldsmith beaded border edges!
    """
    pitch = TILE_W / 3.0  # 53.333 mm
    ribbon_parts: list[mf.Manifold] = _anchor_rails(z_top=4.80)
    pierce_cuts: list[mf.Manifold] = []
    trim_rails: list[mf.Manifold] = []

    ys = np.linspace(0.5, 205.5, 180)
    u = (ys - 3.0) / 200.0
    slope_len = math.hypot(106.67, 200.0)

    # 3 Wide Right-Twisting Primary Damascus Armor Ribbons (`15.4 mm` wide, +240 deg twist -> 28 deg overhang!)
    # + 3 Sleeker Counter-Twisting Under-Ribbons (`11.2 mm` wide, -120 deg twist, recessed at z=4.7 mm for true weave!)
    for k in range(-3, 7):
        x0 = k * pitch
        xs_p = x0 + 106.67 * u
        pts_p = np.column_stack([xs_p, ys])
        nx = -200.0 / slope_len
        ny = 106.67 / slope_len

        # Wide sculpted primary Damascus ribbon (`half_w = 7.7 mm` = 15.4 mm wide!)
        ribbon_parts.append(fp.sweep_openwork_bar(
            pts_p, half_w=7.70, height_z=6.20, profile_kind="molded_tracery",
            z_bot=-0.45, cap_round_ends=False, name="t07_damascus_ribbon"
        ))
        # Raised twin goldsmith border rails flanking the pierced jeweler's filigree strip (`+-6.2 mm`!)
        for side in (-1.0, +1.0):
            pts_ed = pts_p + (side * 6.25) * np.array([[nx, ny]])
            trim_rails.append(fp.sweep_openwork_bar(
                pts_ed, half_w=1.55, height_z=6.85, profile_kind="forged_gothic",
                z_bot=-0.42, cap_round_ends=False, name="t07_border_rail"
            ))

        # Carve alternating Jeweler's Filigree Diamond Oculi + Twin Spark-Slits RIGHT THROUGH the ribbon!
        ang_rad = math.atan2(200.0, 106.67)  # tangent angle along ribbon
        ut = np.array([math.cos(ang_rad), math.sin(ang_rad)])
        un = np.array([-math.sin(ang_rad), math.cos(ang_rad)])
        for j, u_p in enumerate(np.linspace(0.05, 0.95, 13)):
            cx = x0 + 106.67 * u_p
            cy = 3.0 + 200.0 * u_p
            c_xy = np.array([cx, cy])
            if j % 2 == 0:
                # Crisp 45-deg beveled elongated glowing diamond oculus (`9.2 x 6.2 mm` -> bright jewel spark!)
                d_pts = np.array([
                    c_xy + 4.8 * ut,
                    c_xy + 3.2 * un,
                    c_xy - 4.8 * ut,
                    c_xy - 3.2 * un,
                ])
                r0 = np.column_stack([d_pts, np.full(4, -2.0)])
                r1 = np.column_stack([d_pts * 1.0, np.full(4, 10.0)])
                # Slightly flare top cutout for crisp beveled window rim!
                d_top = c_xy[None, :] + 1.24 * (d_pts - c_xy[None, :])
                r_mid = np.column_stack([d_pts, np.full(4, 3.2)])
                r_top = np.column_stack([d_top, np.full(4, 9.0)])
                pierce_cuts.append(cp.build_lofted_solid([r0, r_mid, r_top], cap_ends=True, name="t07_dia_cut"))
            else:
                # Paired twin flanking jeweler's filigree spark-diamonds!
                for s_off in (-2.5, +2.5):
                    sc = c_xy + s_off * un
                    d_pts = np.array([sc + 3.0 * ut, sc + 1.55 * un, sc - 3.0 * ut, sc - 1.55 * un])
                    d_top = sc[None, :] + 1.22 * (d_pts - sc[None, :])
                    r0 = np.column_stack([d_pts, np.full(4, -2.0)])
                    r1 = np.column_stack([d_pts, np.full(4, 3.2)])
                    r2 = np.column_stack([d_top, np.full(4, 9.0)])
                    pierce_cuts.append(cp.build_lofted_solid([r0, r1, r2], cap_ends=True, name="t07_twin_cut"))

        # Counter-helical recessed structural lace-ribbon weaving cleanly UNDER the primary pierced Damascus ribbon!
        xs_u = (k + 0.5) * pitch - 106.67 * u
        ribbon_parts.append(fp.sweep_openwork_bar(
            np.column_stack([xs_u, ys]), half_w=3.20, height_z=4.25,
            profile_kind="forged_gothic", z_bot=-0.45, cap_round_ends=False, name="t07_under_rib"
        ))

    base_solid = cp.batch_add(ribbon_parts) - cp.batch_add(pierce_cuts)
    return base_solid + cp.batch_add(trim_rails)


# ==============================================================================
# MASTER BUILDER FOR ALL 7 V5 NEXT-LEVEL LAB PROTOTYPES
# ==============================================================================
def build_v5_tech_shaft(
    spec: dict,
    collars: mf.Manifold,
    plait_bot: mf.Manifold,
    plait_top: mf.Manifold,
    cutter: mf.Manifold,
    z_clip: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    out_stl_dir: Path,
    round_tag: str,
) -> dict:
    ts = time.perf_counter()
    slug = f"{spec['stem']}_{round_tag}.stl"
    title = spec["title"]

    if spec.get("direct_cyl", False):
        # Technique 04 builds directly in 3D cylindrical space (flying buttresses break Ø62 mm!)
        combined = spec["cyl_fn"](collars) + plait_bot + plait_top
        combined = combined ^ staff_kit.cyl_tube(0.0, 52.0, 0.0, SHAFT_H, segs=160)
    else:
        m_fil_flat = spec["fil_fn"]()
        fil_cyl = wrap3.wrap_periodic_360(
            m_fil_flat, y0_src=0.0, y1_src=206.0, z0_dst=22.0, z1_dst=228.0,
            r_zero=spec.get("r_zero", 23.88), z_scale=spec.get("z_scale", 0.90),
            max_edge=spec.get("fil_max_edge", 1.85), flip_y=False,
        )
        if spec.get("post_warp_fn") is not None:
            fil_cyl = spec["post_warp_fn"](fil_cyl)
        combined = (collars + plait_bot + plait_top + fil_cyl) ^ z_clip

    m_shaft = qa.ground_manifold(combined - cutter, center_xy=False)
    comps = m_shaft.decompose()
    real_comps = [c for c in comps if c.volume() > 1.0]
    if len(real_comps) != len(comps) and real_comps:
        m_shaft = staff_kit.batch_add(real_comps)

    out_p = out_stl_dir / slug
    qa.write_binary_stl(m_shaft, out_p, header_text=f"@cosplaydad3d V5 Lab {title} {round_tag}")
    rep = v4.msu.audit_stl_watertight(out_p)
    if not rep["is_closed_manifold"]:
        try:
            rep = v4.seal_if_needed(out_p)
        except Exception as exc:
            print(f"    [WARN] seal_if_needed fallback on {slug}: {exc}")
            # Re-write pure manifold3d mesh cleanly
            qa.write_binary_stl(m_shaft, out_p, header_text=f"@cosplaydad3d V5 Lab {title} {round_tag}")
            rep = v4.msu.audit_stl_watertight(out_p)

    try:
        m_final = wrap3.load_stl_as_manifold(out_p)
    except Exception:
        m_final = m_shaft
    isl = len(m_final.decompose())

    colls = {k: round(max(0.0, (m_final ^ s).volume()), 4) for k, s in coll_solids.items()}
    struct = v4.measure_structural_and_light_metrics(out_p)
    tm_sh = trimesh.load(str(out_p), process=False)
    bb = tm_sh.bounds[1] - tm_sh.bounds[0]
    pla_g = round(m_final.volume() * 0.00124, 1)
    ok = rep["is_closed_manifold"] and (isl == 1) and all(v == 0.0 for v in colls.values())

    print(
        f"  [{'PASS' if ok else 'FAIL'}] {slug:48s} | {rep['triangles']:>7,} tris | "
        f"OD {max(bb[0], bb[1]):5.2f}x{bb[2]:5.1f} | {pla_g:5.1f}g | "
        f"open={rep['open_edges']} nm={rep['nonmanifold_edges']} isl={isl} | "
        f"min_x={struct['min_xsec_mm2']:5.1f} avg_x={struct['avg_xsec_mm2']:5.1f} open%={struct['geo_open_light_pct']:4.1f} | "
        f"coll={list(colls.values())} | {time.perf_counter()-ts:.1f}s"
    )
    return {
        "idx": spec["idx"], "round": round_tag, "slug": slug, "title": title,
        "tris": int(rep["triangles"]), "od_mm": round(float(max(bb[0], bb[1])), 2),
        "h_mm": round(float(bb[2]), 2), "pla_g": pla_g,
        "watertight": rep, "islands": isl, "collisions_mm3": colls,
        "structural_and_light": struct, "ok": ok,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="R1", help="Iteration tag (R1, R2, R3)")
    ap.add_argument("--only", type=int, nargs="*", help="Only build specific tech indices (1..7)")
    args = ap.parse_args()
    only_set = set(args.only) if args.only else None

    t0 = time.perf_counter()
    drive_root = Path(path_config.find_drive_root())
    mw42_dir = drive_root / "04_MakerWorld_Models" / staff_kit.MODEL_SLUG
    core_dir = mw42_dir / "05_Final_STL_Under500k"
    v4_dir = core_dir / "V4_Living_Bronze_250mm_7Pack"
    lab_dir = core_dir / "V5_NextLevel_Techniques_Lab"
    pic_dir = lab_dir / "Pictures"
    lab_dir.mkdir(parents=True, exist_ok=True)
    pic_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== V5 Next-Level Skunkworks Lab ({args.round}): Building Shared 250 mm MW_42 Chassis ===")
    collars = v4.build_v4_revolved_collars_and_sleeves(segs=160)
    m_plait_flat = v4.build_v4_plait_only_flat()
    plait_bot = wrap3.wrap_periodic_360(
        m_plait_flat, y0_src=0.0, y1_src=23.0, z0_dst=0.0, z1_dst=23.0,
        r_zero=26.80, z_scale=0.78, max_edge=1.6, flip_y=False,
    )
    plait_top = wrap3.wrap_periodic_360(
        m_plait_flat, y0_src=0.0, y1_src=23.0, z0_dst=SHAFT_H - 23.0, z1_dst=SHAFT_H,
        r_zero=26.80, z_scale=0.78, max_edge=1.6, flip_y=True,
    )
    z_clip = staff_kit.cyl_tube(0.0, 44.0, 0.0, SHAFT_H, segs=160)
    cutter = v4.build_v4_250mm_bore_and_sockets_cutter(segs=160)

    m_diff = wrap3.load_stl_as_manifold(v4_dir / "MW42_V4_Core_01_Diffuser_Sleeve_233mm_1p64mm.stl")
    spider_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_03_Connector_A_Permanent_Spider_mm.stl")
    bayo_m_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04A_Bayonet_Takedown_Male_mm.stl")
    bayo_f_src = wrap3.load_stl_as_manifold(core_dir / "EmberCore_Staff_Core_04B_Bayonet_Takedown_Female_mm.stl")
    coll_solids = {
        "v4_diffuser_233": m_diff.translate([0.0, 0.0, 8.50]),
        "spider_bot": spider_src.translate([0.0, 0.0, -12.00]),
        "spider_top": spider_src.translate([0.0, 0.0, SHAFT_H - 12.00]),
        "bayonet_male_bot": bayo_m_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, 12.00]),
        "bayonet_female_top": bayo_f_src.rotate([180.0, 0.0, 0.0]).translate([0.0, 0.0, SHAFT_H + 19.50]),
    }

    specs = [
        dict(idx=1, stem="V5_Tech01_DualLayer_Parallax_Cage", title="Tech 01: Dual-Layer Air-Gap Parallax Cage",
             fil_fn=build_tech01_dual_layer_parallax, fil_max_edge=1.95),
        dict(idx=2, stem="V5_Tech02_Helical_Elder_Roots", title="Tech 02: Continuous 240° Helical Elder-Roots",
             fil_fn=build_tech02_helical_elder_roots, fil_max_edge=2.00),
        dict(idx=3, stem="V5_Tech03_Hammered_Runic_Relic", title="Tech 03: Hammered Voronoi Forge + Glowing Runes",
             fil_fn=build_tech03_hammered_runic_relic, post_warp_fn=apply_3d_hammered_forge_planishing, fil_max_edge=1.55),
        dict(idx=4, stem="V5_Tech04_Flying_Buttress_Relic", title="Tech 04: Silhouette-Breaking Flying Buttresses (Ø75 mm)",
             direct_cyl=True, cyl_fn=build_tech04_flying_buttress_cyl),
        dict(idx=5, stem="V5_Tech05_Voronoi_Mithril_BoneLace", title="Tech 05: Periodic Graded Voronoi Mithril Bone-Lace",
             fil_fn=build_tech05_voronoi_bone_lace, fil_max_edge=1.85),
        dict(idx=6, stem="V5_Tech06_Macro_Phoenix_Wings", title="Tech 06: 180° Macro Layered Phoenix Wings Bas-Relief",
             fil_fn=build_tech06_macro_phoenix_wings, fil_max_edge=1.95),
        dict(idx=7, stem="V5_Tech07_Pierced_Damascus_Ribbons", title="Tech 07: Two-Scale Pierced Damascus Armor Ribbons",
             fil_fn=build_tech07_pierced_damascus_ribbons, fil_max_edge=1.85),
    ]

    qa_path = lab_dir / f"v5_lab_{args.round}_qa.json"
    existing = {r["idx"]: r for r in json.loads(qa_path.read_text(encoding="utf-8"))} if qa_path.exists() else {}

    for sp in specs:
        if only_set is not None and sp["idx"] not in only_set:
            continue
        rec = build_v5_tech_shaft(sp, collars, plait_bot, plait_top, cutter, z_clip, coll_solids, lab_dir, args.round)
        existing[sp["idx"]] = rec

    ordered = [existing[i] for i in sorted(existing.keys())]
    qa_path.write_text(json.dumps(ordered, indent=2), encoding="utf-8")
    all_ok = all(r["ok"] for r in ordered) and (only_set is not None or len(ordered) == 7)
    print(f"\nV5 LAB ({args.round}) DONE in {time.perf_counter()-t0:.1f}s | ALL_PASS={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
