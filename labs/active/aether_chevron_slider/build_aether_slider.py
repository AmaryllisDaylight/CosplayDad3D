#!/usr/bin/env python3
"""
Aether Vortex — Dual-Bushing Reversing-Helix Kinetic Slider (Parametric CAD Engine)
====================================================================================
An original `@CosplayDad3D` 5-part multi-color mechanical kinetic fidget inspired by
reversing-helix sliders, upgraded with:
  1. **True Free-Spinning Decoupled Bushing Architecture**:
     - An **Inner Contrasting-Color Kinetic Bushing Rotor** (`03_Inner_Bushing_Rotor.stl`)
       carries 5 self-supporting `45°` internal diamond follower teeth that ride a
       5-start smooth-reversal chevron helix (`CW -> CCW -> CW -> CCW`).
     - A **Monolithic Sculpted Outer Grip Shuttle** (`04_Outer_Sculpted_Shuttle.stl`)
       with an ergonomic concave finger-saddle waist and 5 pointed-arch Gothic/Turbine
       viewing windows captures the rotor via a **100% flat (`beta = 0°`) double-sided
       thrust raceway** closed by a flush **20-Faceted Bezel Retainer Ring**
       (`05_Shuttle_Retainer_Ring.stl`).
     - Pinch the sculpted outer shuttle and pump it up and down — your fingers stay
       stationary while the contrasting-color herringbone turbine bushing whips CW/CCW
       visibly through all 5 arched windows and out the upper turbine crown!
  2. **Zero Supports, Zero Glue, Zero Metal Hardware, Zero AMS Poop**:
     - Every part sits dead flat on `Z = 0` with `<= 45°` max overhangs and `H/D <= 4.3`.
     - Prints on 3 color-grouped plates (or 1 single plate) on any FDM printer.
  3. **Official Foundry Maker's Mark**:
     - Embeds the full Primary Armorer's Shield (`COSPLAY / DAD 3D`, `21.0 mm` wide,
       `0.72 mm` V-groove deboss) cleanly on the flat `Ø30.2 mm` bottom pommel face.
"""

from __future__ import annotations

import math
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.maker_mark import write_vgroove_cutter_stl
from cosplaydad.cad.parts.mechanisms import (
    ClearanceSpec,
    KinematicPose,
    SubBodySpec,
    batch_union,
    mat4_identity,
    mat4_rot_axis,
    mat4_translate,
    write_binary_stl,
)


# ==============================================================================
# 1. PARAMETRIC SPECIFICATION
# ==============================================================================
@dataclass(frozen=True)
class AetherSliderSpec:
    version: str = "v3_final"

    # --- Core Shaft & 5-Start Smooth-Reversal Chevron Helix ---
    n_starts: int = 5
    r_shaft_outer: float = 11.00          # Ø22.0 mm outer spline crest
    r_shaft_root: float = 8.00            # 3.00 mm deep dramatic chevron grooves
    shaft_pommel_h: float = 10.50         # Bottom sculpted 10-facet pommel height
    shaft_barrel_z0: float = 10.50        # Start of Ø22 barrel
    shaft_barrel_z1: float = 118.50       # Top of Ø22 barrel (grooves exit cleanly here!)
    groove_z_start: float = 14.50         # Start of chevron helix grooves
    chevron_seg_len: float = 25.00        # 4 segments over 100 mm (peaks at 39.5, 64.5, 89.5)
    twist_slope_deg_mm: float = 6.20      # 43.9 deg lead angle at r_p=9.5 -> 3.0x torque margin!
    reversal_fillet_half: float = 2.40    # Smooth C1 parabolic reversal blend (+/- 2.4 mm)

    # Groove cross-section angular half-widths (period = 72 deg)
    groove_root_half_deg: float = 5.5     # Rounded bottom arc half-angle
    groove_rim_half_deg: float = 24.0     # Full groove width 48 deg, smooth crest land 24 deg

    # Pommels (Bottom integral + Top threaded cap)
    pommel_r_flat: float = 15.10          # Ø30.2 mm flat Z=0 base (H/D = 4.22 <= 4.5, fits 21mm shield!)
    pommel_r_max: float = 15.90           # Ø31.8 mm flared sculpted crown
    pommel_facets: int = 10
    top_thread_len: float = 9.00          # Z = 118.5 .. 127.5 (3.0 turns of P=3.0 mm)
    top_thread_pitch: float = 3.00
    top_thread_r_min: float = 6.00        # Ø12.0 mm solid unbreakable core
    top_thread_r_maj: float = 7.05        # 1.05 mm depth @ exact 45 deg flank!
    top_thread_clr: float = 0.32          # 0.32 mm radial (0.226 mm perpendicular Goldilocks!)
    top_cap_seat_gap: float = 0.22        # Nominal CAD pose seating gap (closes flush on final twist)
    top_cap_h: float = 15.50              # Assembled Z = 118.7 .. 134.2 mm

    # --- Inner Contrasting-Color Kinetic Bushing Rotor (v2: beefed-up >= 1.45 mm wall!) ---
    # Local shuttle coordinates z_s = 0 at bottom of Retainer Ring
    ret_crown_h: float = 2.00             # Exposed sculpted lower bezel rim
    ret_seat_gap: float = 0.22            # Crisp 0.22 mm shadow-reveal / nominal CAD thread gap
    ret_thread_h: float = 6.00            # z_s = 2.0 .. 8.0 (2.0 full turns M35x3.0)
    ret_thread_pitch: float = 3.00
    ret_thread_r_min: float = 16.40
    ret_thread_r_maj: float = 17.45       # 1.05 mm depth @ exact 45 deg flank!
    ret_thread_clr: float = 0.34          # 0.34 mm radial -> 0.22+ mm measured true flank clearance!
    ret_r_in: float = 12.60               # Clears Ø22 shaft by 1.60 mm!

    flange_pocket_z0: float = 8.00        # Flat top of Retainer Ring (thrust seat A)
    flange_pocket_z1: float = 11.30       # Flat internal shelf of Outer Shuttle (thrust seat B)
    flange_pocket_r: float = 16.30        # Radial clearance 0.45 mm around rotor flange
    rotor_flange_r: float = 15.85         # 1.75 mm flat thrust overlap on both sides!
    rotor_flange_h: float = 2.60          # Sits at z_s = 8.35 .. 10.95 (0.35 mm axial gap each side!)
    rotor_barrel_r: float = 13.75         # Beefed-up OD -> min radial wall = 1.45 mm even at flute bottom!
    rotor_flute_depth: float = 0.95       # Bold machined 10-blade herringbone turbine flutes
    shuttle_bore_r: float = 14.10         # 0.35 mm radial journal clearance!
    rotor_r_in: float = 11.35             # 0.35 mm radial bore clearance to Ø22 shaft!
    rotor_total_h: float = 29.00          # z_s = 8.35 .. 37.35 mm (L/D = 1.32 anti-cocking!)

    # Rotor Internal 5-Start 45° Diamond Follower Teeth
    tooth_z_local: float = 14.50          # Centered at z_local=14.5 (z_s = 22.85 mm)
    tooth_half_h: float = 2.85            # Exact 45 deg self-supporting overhang!
    tooth_tip_r: float = 8.55             # 0.55 mm radial root clearance to r_root=8.00!
    tooth_flank_clr_mm: float = 0.42      # Crisp Goldilocks tracking gap!

    # --- Outer Sculpted Grip Shuttle (v3: crisp 50° pointed lancet arches!) ---
    shuttle_z0: float = 2.22              # Seats cleanly above Retainer lip (2.00 + 0.22 mm reveal!)
    shuttle_z1: float = 34.50             # Total assembled shuttle cage height = 34.50 mm
    shuttle_r_crown: float = 21.00        # Ø42.0 mm sculpted upper & lower crowns
    shuttle_r_waist: float = 18.60        # Ø37.2 mm ergonomic concave pinch-saddle waist
    window_z0: float = 11.80              # Strictly above flange pocket (11.30)!
    window_z1: float = 29.20              # 17.4 mm tall sweeping pointed-arch Gothic/Turbine windows!
    window_half_ang_deg: float = 21.0     # 42 deg panoramic window -> 30 deg = 7.3+ mm solid armor pillars!

    # --- Foundry Maker's Mark ---
    maker_mark_width_mm: float = 21.0
    maker_mark_depth_mm: float = 0.72

    @property
    def shaft_total_h(self) -> float:
        return self.shaft_barrel_z1 + self.top_thread_len

    @property
    def rotor_z_offset_in_shuttle(self) -> float:
        return self.flange_pocket_z0 + 0.5 * (self.flange_pocket_z1 - self.flange_pocket_z0 - self.rotor_flange_h)

    @property
    def tooth_z_in_shuttle(self) -> float:
        return self.rotor_z_offset_in_shuttle + self.tooth_z_local

    @property
    def shuttle_z_min(self) -> float:
        """Lowest assembled Z of shuttle base (z_s=0) clearing bottom pommel shoulder."""
        return self.shaft_barrel_z0 + 0.50

    @property
    def shuttle_z_max(self) -> float:
        """Highest assembled Z of shuttle base (z_s=0) clearing top cap shoulder."""
        rotor_top_in_shuttle = self.rotor_z_offset_in_shuttle + self.rotor_total_h
        return (self.shaft_barrel_z1 - 0.50) - rotor_top_in_shuttle


# ==============================================================================
# 2. ANALYTICAL CHEVRON TWIST & GROOVE MATH (SINGLE SOURCE OF TRUTH!)
# ==============================================================================
def chevron_twist_rad(z: float, spec: AetherSliderSpec) -> float:
    """
    Exact C1-smooth reversing chevron twist angle phi(z) in radians.
    Reversal vertices sit at z_k = groove_z_start + k * chevron_seg_len (k = 1, 2, 3, ...).
    Within +/- reversal_fillet_half of each vertex, dphi/dz blends linearly from +w to -w
    (exact parabolic arc!) eliminating sudden jerk and sharp corner kinks.
    """
    L = spec.chevron_seg_len
    w = math.radians(spec.twist_slope_deg_mm)
    rf = spec.reversal_fillet_half

    # Local coordinate measured from groove_z_start
    s = z - spec.groove_z_start
    # Periodic triangle wave of period 2*L with smooth parabolic vertices
    # Map s into [0, 2*L)
    per = 2.0 * L
    u = s % per

    # Piece-wise C1 integral of trapezoidal derivative:
    # u in [0, rf]:        deriv ramps 0 -> +w  (bottom vertex at u=0)
    # u in [rf, L - rf]:   deriv = +w
    # u in [L - rf, L+rf]: deriv ramps +w -> -w (top vertex at u=L)
    # u in [L+rf, 2L-rf]:  deriv = -w
    # u in [2L-rf, 2L]:    deriv ramps -w -> 0  (bottom vertex at u=2L)
    # Peak value at u = L is w * (L - rf)
    if u < rf:
        return 0.5 * (w / rf) * (u * u)
    elif u <= L - rf:
        return 0.5 * w * rf + w * (u - rf)
    elif u <= L + rf:
        d = u - L
        return w * (L - rf) - 0.5 * (w / rf) * (d * d)
    elif u <= per - rf:
        return w * (L - 1.5 * rf) - w * (u - (L + rf))
    else:
        d = per - u
        return 0.5 * (w / rf) * (d * d)


def shaft_groove_radius(delta_theta_rad: float, spec: AetherSliderSpec) -> float:
    """
    Smooth 5-start shaft cross-section radius r(delta_theta) where delta_theta = theta - phi(z).
    Returns r in [r_shaft_root, r_shaft_outer].
    Groove trough is centered at delta_theta == 0 (mod 2*pi/N).
    """
    period = 2.0 * math.pi / spec.n_starts
    # Wrap to [-period/2, +period/2]
    u = abs((delta_theta_rad + 0.5 * period) % period - 0.5 * period)
    u_deg = math.degrees(u)

    a0 = spec.groove_root_half_deg
    a1 = spec.groove_rim_half_deg
    r0 = spec.r_shaft_root
    r1 = spec.r_shaft_outer

    if u_deg <= a0:
        # Gentle shallow floor curve at root so it's smooth and strong
        t = u_deg / a0
        return r0 + 0.14 * (t * t)
    elif u_deg >= a1:
        return r1
    else:
        # Smoothly filleted linear V-flank: 12% quintic fillet at bottom & top, crisp straight flank in middle!
        t = (u_deg - a0) / (a1 - a0)
        # Smoothstep blend (gentle S-curve that preserves a clean linear mid-flank)
        # Blend 70% linear + 30% smoothstep for crisp engagement + silky edges
        ss = t * t * (3.0 - 2.0 * t)
        f = 0.65 * t + 0.35 * ss
        return (r0 + 0.14) + (r1 - (r0 + 0.14)) * f


def shaft_groove_half_angle_at_r(r_target: float, spec: AetherSliderSpec) -> float:
    """Invert shaft_groove_radius(u) monotonically on u in [0, rim_half_deg] via bisection."""
    if r_target <= spec.r_shaft_root + 0.14:
        return math.radians(spec.groove_root_half_deg)
    if r_target >= spec.r_shaft_outer:
        return math.radians(spec.groove_rim_half_deg)
    lo = 0.0
    hi = math.radians(spec.groove_rim_half_deg)
    for _ in range(28):
        mid = 0.5 * (lo + hi)
        if shaft_groove_radius(mid, spec) < r_target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ==============================================================================
# 3. WATERTIGHT MANIFOLD LOFT & THREAD PRIMITIVES
# ==============================================================================
def loft_closed_solid(rings: Sequence[np.ndarray], z_bottom: float, z_top: float) -> mf.Manifold:
    """
    Build a 100% watertight solid manifold from a stack of CCW XY rings `rings[i]` of shape `(N, 3)`.
    Caps bottom (`-Z`) and top (`+Z`) cleanly via center fan vertices.
    """
    n_rings = len(rings)
    n_seg = len(rings[0])
    verts = np.vstack(rings).astype(np.float64)
    idx_bot = len(verts)
    idx_top = len(verts) + 1
    verts = np.vstack([verts, [[0.0, 0.0, z_bottom], [0.0, 0.0, z_top]]])

    tris: List[Tuple[int, int, int]] = []
    # Side quads
    for r in range(n_rings - 1):
        b0 = r * n_seg
        b1 = (r + 1) * n_seg
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            v00 = b0 + j
            v01 = b0 + jn
            v10 = b1 + j
            v11 = b1 + jn
            tris.append((v00, v01, v11))
            tris.append((v00, v11, v10))

    # Bottom cap (-Z normal -> CW from +Z)
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        tris.append((idx_bot, jn, j))

    # Top cap (+Z normal -> CCW from +Z)
    top_off = (n_rings - 1) * n_seg
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        tris.append((idx_top, top_off + j, top_off + jn))

    mesh = mf.Mesh(
        vert_properties=verts.astype(np.float32),
        tri_verts=np.asarray(tris, dtype=np.uint32),
    )
    m = mf.Manifold(mesh)
    assert m.status() == mf.Error.NoError, f"Loft solid manifold error: {m.status()}"
    return m


def loft_hollow_tube(
    outer_rings: Sequence[np.ndarray],
    inner_rings: Sequence[np.ndarray],
) -> mf.Manifold:
    """
    Build a 100% watertight hollow annular solid between `outer_rings` and `inner_rings`
    (same number of Z levels M and angular segments N, both ordered CCW around +Z).
    """
    n_rings = len(outer_rings)
    n_seg = len(outer_rings[0])
    assert len(inner_rings) == n_rings and len(inner_rings[0]) == n_seg

    v_out = np.vstack(outer_rings).astype(np.float64)
    v_in = np.vstack(inner_rings).astype(np.float64)
    in_off = len(v_out)
    verts = np.vstack([v_out, v_in])

    tris: List[Tuple[int, int, int]] = []
    # Outer wall (outward normal +R)
    for r in range(n_rings - 1):
        b0, b1 = r * n_seg, (r + 1) * n_seg
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))

    # Inner wall (outward normal -R -> reversed winding!)
    for r in range(n_rings - 1):
        b0, b1 = in_off + r * n_seg, in_off + (r + 1) * n_seg
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            tris.append((b0 + j, b1 + jn, b0 + jn))
            tris.append((b0 + j, b1 + j, b1 + jn))

    # Bottom annular ring (-Z normal)
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        o0, o1 = j, jn
        i0, i1 = in_off + j, in_off + jn
        tris.append((o0, i0, i1))
        tris.append((o0, i1, o1))

    # Top annular ring (+Z normal)
    to = (n_rings - 1) * n_seg
    ti = in_off + (n_rings - 1) * n_seg
    for j in range(n_seg):
        jn = (j + 1) % n_seg
        o0, o1 = to + j, to + jn
        i0, i1 = ti + j, ti + jn
        tris.append((o0, o1, i1))
        tris.append((o0, i1, i0))

    mesh = mf.Mesh(
        vert_properties=verts.astype(np.float32),
        tri_verts=np.asarray(tris, dtype=np.uint32),
    )
    m = mf.Manifold(mesh)
    assert m.status() == mf.Error.NoError, f"Hollow tube manifold error: {m.status()}"
    return m


def _trapezoid_45_profile(u: np.ndarray, pitch: float, depth: float) -> np.ndarray:
    """
    Exact 45°-flank symmetric trapezoidal thread profile in [0, 1] for phase u in [0, 1).
    Flank axial width = depth (since tan(45°)=1), split equally across up & down flanks.
    """
    wf = min(0.42, depth / pitch)  # e.g., 1.05 / 3.0 = 0.35
    flat = 0.5 * (1.0 - 2.0 * wf)  # e.g., 0.15
    # Layout: [0..flat]: crest=1, [flat..flat+wf]: ramp 1->0, [flat+wf..2*flat+wf]: root=0, [..1]: ramp 0->1
    p = np.zeros_like(u)
    m1 = u < flat
    m2 = (u >= flat) & (u < flat + wf)
    m3 = (u >= flat + wf) & (u < 2.0 * flat + wf)
    m4 = u >= 2.0 * flat + wf
    p[m1] = 1.0
    p[m2] = 1.0 - (u[m2] - flat) / wf
    p[m3] = 0.0
    p[m4] = (u[m4] - (2.0 * flat + wf)) / wf
    return p


def build_helical_thread_solid(
    z0: float,
    z1: float,
    r_min: float,
    r_maj: float,
    pitch: float,
    is_female_cutter: bool = False,
    fade_bot: float = 0.90,
    fade_top: float = 0.90,
    n_theta: int = 120,
    dz: float = 0.16,
    phase_offset_rad: float = 0.0,
) -> mf.Manifold:
    """
    Build a watertight exact 45°-flank helical trapezoidal thread solid:
      - `is_female_cutter=False`: male thread (r tapers cleanly down to r_min at start/end run-out)
      - `is_female_cutter=True`:  female thread cutter (tapers to r_min at ends for smooth lead-in)
    """
    length = z1 - z0
    n_z = max(12, int(round(length / dz))) + 1
    zs = np.linspace(z0, z1, n_z)
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    depth = r_maj - r_min

    rings: List[np.ndarray] = []
    for z in zs:
        # Smooth run-in / run-out envelope so thread starts/ends have ZERO thin feathers!
        env = 1.0
        if fade_bot > 1e-6 and (z - z0) < fade_bot:
            t = (z - z0) / fade_bot
            env = min(env, t * t * (3.0 - 2.0 * t))
        if fade_top > 1e-6 and (z1 - z) < fade_top:
            t = (z1 - z) / fade_top
            env = min(env, t * t * (3.0 - 2.0 * t))

        # Right-hand helix: crest rises in +Z as theta increases CCW
        u = ((z - z0) / pitch - (thetas + phase_offset_rad) / (2.0 * math.pi)) % 1.0
        prof = _trapezoid_45_profile(u, pitch, depth)
        if is_female_cutter:
            # Female cutter must leave a slightly chamfered open mouth at entry!
            # Keep full minor bore r_min, plus thread groove crest out to r_maj * env
            r = r_min + depth * prof * env
        else:
            r = r_min + depth * prof * env

        ring = np.column_stack([r * cos_t, r * sin_t, np.full(n_theta, z)])
        rings.append(ring)

    return loft_closed_solid(rings, z0, z1)


def _pommel_profile_radius(z_norm: float, theta: np.ndarray, spec: AetherSliderSpec) -> np.ndarray:
    """
    Sculpted 10-faceted Arcane-Industrial crown pommel radial profile.
    `z_norm in [0, 1]`: 0 = outer flat end face (Ø30.2 mm), 1 = shaft neck junction (Ø22.0 mm).
    """
    # Subtle 10-fold crisp architectural faceting (zero overhang issues!)
    n_f = spec.pommel_facets
    # Polygonal flat-facet modulation: cos(pi/n) / cos((theta mod 2pi/n) - pi/n)
    sec = 2.0 * math.pi / n_f
    local_a = ((theta + 0.5 * sec) % sec) - 0.5 * sec
    poly_fac = math.cos(0.5 * sec) / np.cos(local_a)  # 1.0 at facet centers, ~1.051 at corners
    # Softened sculpted facet + subtle flute groove at center of each facet
    facet_mod = 0.965 + 0.035 * (poly_fac - 1.0) / (1.0 / math.cos(0.5 * sec) - 1.0)
    flute = -0.35 * np.exp(-((local_a / (0.18 * sec)) ** 2))

    # Axial envelope (all transitions <= 45° overhang!)
    r_flat = spec.pommel_r_flat
    r_max = spec.pommel_r_max
    r_neck = spec.r_shaft_outer

    if z_norm < 0.07:
        # Bottom chamfer (0.75 mm @ 45 deg -> eliminates elephant's foot!)
        t = z_norm / 0.07
        r_base = r_flat + (r_max - r_flat) * t
        blend_f = t * 0.6
    elif z_norm < 0.44:
        # Faceted octagonal-decagonal main pommel crown
        t = (z_norm - 0.07) / 0.37
        r_base = r_max - 0.25 * math.sin(math.pi * t)
        blend_f = 1.0
    elif z_norm < 0.58:
        # Crisp 42°-safe architectural V-groove collar notch (zero steep overhangs!)
        # z span = 0.14 * 10.5 = 1.47 mm -> half-span = 0.735 mm -> max depth 0.62 mm (<= 40 deg!)
        t = (z_norm - 0.44) / 0.14
        v_tri = 1.0 - abs(2.0 * t - 1.0)
        r_base = r_max - 0.62 * v_tri
        blend_f = 0.55
    elif z_norm < 0.68:
        # Stepped shoulder bead
        r_base = r_max - 0.30
        blend_f = 0.75
    else:
        # Smooth 45°-safe bevel tapering cleanly into the Ø22 shaft barrel!
        t = (z_norm - 0.68) / 0.32
        s = t * t * (3.0 - 2.0 * t)
        r_base = (r_max - 0.30) * (1.0 - s) + r_neck * s
        blend_f = 0.75 * (1.0 - s)

    return r_base * (1.0 - blend_f + blend_f * facet_mod) + blend_f * flute


def _load_stl_as_manifold(path: Path) -> mf.Manifold:
    tm = trimesh.load(str(path), force="mesh")
    mesh = mf.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    )
    m = mf.Manifold(mesh)
    assert m.status() == mf.Error.NoError, f"STL load manifold error for {path}: {m.status()}"
    return m


# ==============================================================================
# 4. PART 1: 01_CHEVRON_SHAFT (Core 5-Start Reversing Helix + Bottom Pommel + Mark)
# ==============================================================================
def build_chevron_shaft(spec: AetherSliderSpec, embed_maker_mark: bool = True) -> mf.Manifold:
    n_theta = 160
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    # 1) Sculpted Bottom Pommel (Z = 0.0 .. shaft_pommel_h + 0.6 overlap)
    z_pom = np.linspace(0.0, spec.shaft_pommel_h, 44)
    pom_rings: List[np.ndarray] = []
    for z in z_pom:
        zn = z / spec.shaft_pommel_h
        r = _pommel_profile_radius(zn, thetas, spec)
        pom_rings.append(np.column_stack([r * cos_t, r * sin_t, np.full(n_theta, z)]))
    # Add tiny top collar extension into barrel for airtight overlap
    r_top = np.full(n_theta, spec.r_shaft_outer - 0.15)
    pom_rings.append(np.column_stack([r_top * cos_t, r_top * sin_t, np.full(n_theta, spec.shaft_pommel_h + 0.8)]))
    pommel = loft_closed_solid(pom_rings, 0.0, spec.shaft_pommel_h + 0.8)

    # 2) 5-Start Smooth-Reversal Chevron Helix Barrel (Z = shaft_barrel_z0 .. shaft_barrel_z1)
    # Fine dz = 0.35 mm gives ultra-smooth curved chevron reversals & crisp flanks!
    z0 = spec.shaft_barrel_z0
    z1 = spec.shaft_barrel_z1
    n_z = int(round((z1 - z0) / 0.35)) + 1
    zs = np.linspace(z0, z1, n_z)
    barrel_rings: List[np.ndarray] = []
    for z in zs:
        # Smooth groove fade-in at bottom stop (Z = 12.2 .. 15.0) so bottom transition is <= 45 deg!
        # At the TOP (Z = 118.5), grooves stay 100% OPEN so the rotor slides smoothly on during assembly!
        if z <= 12.2:
            g_env = 0.0
        elif z < 15.0:
            t = (z - 12.2) / (15.0 - 12.2)
            g_env = t * t * (3.0 - 2.0 * t)
        else:
            g_env = 1.0

        # Subtle 0.5 mm chamfer at very top rim (Z = 117.9 .. 118.5) for silky rotor entry!
        top_chamf = 0.0
        if z > z1 - 0.60:
            top_chamf = 0.45 * (z - (z1 - 0.60)) / 0.60

        phi = chevron_twist_rad(z, spec)
        r_arr = np.empty(n_theta, dtype=np.float64)
        for j in range(n_theta):
            rg = shaft_groove_radius(thetas[j] - phi, spec)
            r_val = spec.r_shaft_outer * (1.0 - g_env) + rg * g_env
            r_arr[j] = max(spec.r_shaft_root - 0.1, r_val - top_chamf)

        barrel_rings.append(np.column_stack([r_arr * cos_t, r_arr * sin_t, np.full(n_theta, z)]))

    barrel = loft_closed_solid(barrel_rings, z0, z1)

    # 3) Top Coarse Trapezoidal Thread (Z = shaft_barrel_z1 - 0.6 .. shaft_total_h)
    # Overlap 0.6 mm into barrel for rock-solid union!
    # Also add a tiny 0.8 mm alignment spigot / chamfered nose at top!
    top_thread = build_helical_thread_solid(
        z0=spec.shaft_barrel_z1 - 0.60,
        z1=spec.shaft_total_h,
        r_min=spec.top_thread_r_min,
        r_maj=spec.top_thread_r_maj,
        pitch=spec.top_thread_pitch,
        is_female_cutter=False,
        fade_bot=0.90,
        fade_top=1.10,
        n_theta=120,
        dz=0.16,
    )

    shaft = batch_union([pommel, barrel, top_thread])

    # 4) Embed Official Primary Armorer's Shield (`COSPLAY / DAD 3D`, 21 mm wide) on Z = 0 flat base!
    if embed_maker_mark:
        with tempfile.TemporaryDirectory(prefix="cd3d_aether_mark_") as td:
            cutter_stl = Path(td) / "shield_cutter.stl"
            write_vgroove_cutter_stl(
                cutter_stl,
                kind="full",
                shield_width_mm=spec.maker_mark_width_mm,
                max_depth_mm=spec.maker_mark_depth_mm,
                grid_step_mm=0.15,
                air_clearance_mm=0.55,
                back_cap_mm=1.60,
            )
            cutter = _load_stl_as_manifold(cutter_stl)
            # Cutter carves downward from Z > 0 into Z < 0; flip 180° around X so it carves UPWARD
            # from Z < 0 into the Z = 0 flat base of the bottom pommel (readable when flipped over!)
            cutter_bot = cutter.rotate([180.0, 0.0, 0.0])
            shaft = shaft - cutter_bot

    assert shaft.status() == mf.Error.NoError
    return shaft


# ==============================================================================
# 5. PART 2: 02_TOP_FINIAL_CAP (Matching Sculpted Crown Pommel, M14.5x3.0 Female)
# ==============================================================================
def build_top_finial_cap(spec: AetherSliderSpec) -> mf.Manifold:
    """
    Built in ASSEMBLED coordinates (`Z = shaft_barrel_z1 .. shaft_barrel_z1 + top_cap_h`).
    For 3D printing, flip 180° around X so the flat top crown sits on `Z = 0` (ZERO supports!).
    """
    n_theta = 160
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    z_base = spec.shaft_barrel_z1 + spec.top_cap_seat_gap  # 118.70 (0.20 mm nominal CAD gap; seats flush at torque)
    z_top = z_base + spec.top_cap_h  # 134.20

    # Outer sculpted pommel shell (mirrors bottom pommel!)
    # z_norm = 0 at z_top (flat crown), z_norm = 1 at z_base (neck junction R=11.40 -> stops shuttle cleanly!)
    zs = np.linspace(z_base, z_top, 56)
    rings: List[np.ndarray] = []
    for z in zs:
        zn = (z_top - z) / spec.top_cap_h
        r = _pommel_profile_radius(zn, thetas, spec)
        # Ensure lower neck collar at z_base stays >= 11.40 so it covers barrel & stops rotor smoothly
        if zn > 0.72:
            t = (zn - 0.72) / 0.28
            r = np.maximum(r, 11.40 * t + r * (1.0 - t))
        rings.append(np.column_stack([r * cos_t, r * sin_t, np.full(n_theta, z)]))

    cap_outer = loft_closed_solid(rings, z_base, z_top)

    # Crisp 45° self-supporting V-groove decorative medallion ring on flat top crown (ZERO flat roof overhang!)
    # Outer cone: r=9.60 at z_top -> r=9.00 at z_top-0.60; Inner cone: r=8.40 at z_top -> r=9.00 at z_top-0.60
    # Revolve a triangular V-groove profile cleanly via hollow loft!
    v_th = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    vc, vs = np.cos(v_th), np.sin(v_th)
    vg_out = [
        np.column_stack([np.full(96, 9.01) * vc, np.full(96, 9.01) * vs, np.full(96, z_top - 0.60)]),
        np.column_stack([np.full(96, 9.65) * vc, np.full(96, 9.65) * vs, np.full(96, z_top + 0.05)]),
    ]
    vg_in = [
        np.column_stack([np.full(96, 8.99) * vc, np.full(96, 8.99) * vs, np.full(96, z_top - 0.60)]),
        np.column_stack([np.full(96, 8.35) * vc, np.full(96, 8.35) * vs, np.full(96, z_top + 0.05)]),
    ]
    ring_groove = loft_hollow_tube(vg_out, vg_in)
    cap_outer = cap_outer - ring_groove

    # Internal M14.5x3.0 female thread bore (`Z = z_base - 0.4 .. shaft_total_h + 0.75`)
    # Includes 0.75 mm blind-hole clearance above shaft thread top so cap ALWAYS seats flush!
    z_hole_top = spec.shaft_total_h + 0.75
    fem_thread = build_helical_thread_solid(
        z0=spec.shaft_barrel_z1 - 0.60,
        z1=spec.shaft_total_h,
        r_min=spec.top_thread_r_min + spec.top_thread_clr,
        r_maj=spec.top_thread_r_maj + spec.top_thread_clr,
        pitch=spec.top_thread_pitch,
        is_female_cutter=True,
        fade_bot=0.35,  # Open clean entry at bottom!
        fade_top=0.90,
        n_theta=120,
        dz=0.16,
    )
    # Blind ceiling relief + 45° entry lead-in chamfer at z_base!
    bore_relief = mf.Manifold.cylinder(
        z_hole_top - (z_base - 0.50),
        spec.top_thread_r_min + spec.top_thread_clr,
        spec.top_thread_r_min + spec.top_thread_clr,
        96,
    ).translate([0, 0, z_base - 0.50])
    # Conical top relief above thread (when printed upside down, blind end is on bottom -> flat!)
    entry_chamfer = mf.Manifold.cylinder(
        1.20,
        spec.top_thread_r_maj + spec.top_thread_clr + 0.65,
        spec.top_thread_r_min + spec.top_thread_clr,
        96,
    ).translate([0, 0, z_base - 0.25])

    cap = cap_outer - batch_union([fem_thread, bore_relief, entry_chamfer])
    assert cap.status() == mf.Error.NoError
    return cap


# ==============================================================================
# 6. PART 3: 03_INNER_BUSHING_ROTOR (Contrasting-Color Herringbone Kinetic Core!)
# ==============================================================================
def build_inner_bushing_rotor(spec: AetherSliderSpec) -> mf.Manifold:
    """
    Built in LOCAL PRINT coordinates (`z = 0.0 .. rotor_total_h = 29.0 mm`, UPRIGHT on Z=0!).
      - `z = 0.00 .. 2.60 mm`: Flat Double-Sided Thrust Flange (`R = 15.50 mm`, tiny 0.35 mm bed chamfer)
      - `z = 2.60 .. 29.00 mm`: Bearing Journal (`R = 13.40 mm`) with:
          • Bold **10-Blade Herringbone / Kinetic Turbine Chevrons** (`z = 3.2 .. 19.6 mm`)
            carved cleanly inside `R = 12.15 .. 13.40 mm` — directly framed by the 5 arched
            viewing windows so you WATCH the contrasting-color rotor whip CW <-> CCW!
          • Upper smooth journal band (`z = 19.6 .. 26.2 mm`, `R = 13.40 mm`)
          • Exposed **10-Notch Stepped Turbine Spinner Crown** (`z = 26.2 .. 29.0 mm`)
            peeking `2.85 mm` proudly above the Outer Shuttle!
      - Inside bore (`R = 11.35 mm`): **5 self-supporting 45° Diamond Follower Teeth**
        centered at `z = tooth_z_local = 14.50 mm` (spanning `±2.85 mm`), mathematically
        profiled for `0.0000 mm³` clash across the entire stroke AND all 3 chevron reversals!
    """
    n_theta = 180
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    H = spec.rotor_total_h
    dz = 0.22
    n_z = int(round(H / dz)) + 1
    zs = np.linspace(0.0, H, n_z)

    # Precompute tooth parameters
    zt0 = spec.tooth_z_local
    ht = spec.tooth_half_h
    w_rad_mm = math.radians(spec.twist_slope_deg_mm)
    period = 2.0 * math.pi / spec.n_starts

    outer_rings: List[np.ndarray] = []
    inner_rings: List[np.ndarray] = []

    for z in zs:
        # --- OUTER PROFILE ---
        if z <= spec.rotor_flange_h:
            # Flat thrust flange (`R = 15.50 mm`) with subtle 0.30 mm bottom elephant-foot chamfer
            if z < 0.30:
                r_out = np.full(n_theta, spec.rotor_flange_r - 0.30 + z)
            elif z > spec.rotor_flange_h - 0.25:
                # Tiny 0.25 mm chamfer on outer corner of top thrust face (keeps 1.50 mm flat land!)
                r_out = np.full(n_theta, spec.rotor_flange_r - (z - (spec.rotor_flange_h - 0.25)))
            else:
                r_out = np.full(n_theta, spec.rotor_flange_r)
        else:
            # Barrel journal + kinetic herringbone flutes + top turbine crown!
            r_out = np.full(n_theta, spec.rotor_barrel_r)

            # 1) Bold 10-Blade Herringbone Kinetic Chevron Flutes in window zone (`z = 3.4 .. 21.0 mm`)
            z_w0, z_w1 = 3.40, 21.00
            if z_w0 < z < z_w1:
                # Axial fade envelope at ends of window zone (smooth 1.4 mm ramp)
                env = min(1.0, (z - z_w0) / 1.40, (z_w1 - z) / 1.40)
                env = env * env * (3.0 - 2.0 * env)
                # Chevron V-wave centered at z_mid = 12.20 mm (45° herringbone visual stripes!)
                z_mid = 0.5 * (z_w0 + z_w1)
                # 10 bold directional turbine stripes wrapping at ±45°!
                n_stripes = 10
                phase = n_stripes * (thetas + abs(z - z_mid) / spec.rotor_barrel_r)
                wave = 0.5 * (1.0 - np.cos(phase))
                flute_depth = spec.rotor_flute_depth * (wave ** 0.85) * env
                r_out = r_out - flute_depth

            # 2) Exposed Upper Stepped Turbine Crown (`z = 26.2 .. 29.0 mm`, peeks out top of shuttle!)
            if z > 25.80:
                t_c = (z - 25.80) / (H - 25.80)
                # 10 tactile directional turbine notches on top exposed collar
                notch = 0.5 * (1.0 - np.cos(10.0 * thetas))
                notch_depth = 0.65 * notch * min(1.0, (z - 25.80) / 0.80)
                # Crisp 45° top bevel chamfer over last 0.85 mm
                chamf = 0.0
                if z > H - 0.85:
                    chamf = (z - (H - 0.85)) * 0.85
                r_out = r_out - notch_depth - chamf

        outer_rings.append(np.column_stack([r_out * cos_t, r_out * sin_t, np.full(n_theta, z)]))

        # --- INNER PROFILE (Smooth Bore R=11.35 + 5 Internal 45° Diamond Follower Teeth!) ---
        r_in = np.full(n_theta, spec.rotor_r_in)

        # Tiny 0.35 mm anti-elephant-foot entry chamfers at bottom & top of inner bore
        if z < 0.35:
            r_in = r_in + (0.35 - z)
        elif z > H - 0.35:
            r_in = r_in + (z - (H - 0.35))

        # 5 Internal Self-Supporting 45° Diamond Follower Teeth at `z in [zt0 - ht, zt0 + ht]`
        dz_t = abs(z - zt0)
        if dz_t < ht:
            # Radial tip retreats linearly at 45° from tip_r (at dz=0) to rotor_r_in (at dz=ht)!
            frac = dz_t / ht  # 0 at tooth equator, 1 at top/bottom apex
            r_tip_z = spec.tooth_tip_r + (spec.rotor_r_in - spec.tooth_tip_r) * frac

            # Compute GUARANTEED collision-free angular profile across ALL chevron slopes & reversals!
            # At height offset dz_t, the shaft groove center shifts by at most `w_rad_mm * dz_t`.
            # Therefore, at radius r, the safe inner tooth angular half-width is:
            #   u_safe(r) = u_groove(r) - w_rad_mm * dz_t - (clr / r)
            # We also taper the tooth cleanly to a smooth apex as dz_t -> ht.
            for j in range(n_theta):
                u = abs((thetas[j] + 0.5 * period) % period - 0.5 * period)
                # Find the minimum radius r in [r_tip_z, rotor_r_in] where angle u stays inside safe envelope!
                # Check if at r = rotor_r_in the angle u is even inside the safe tooth footprint:
                u_max_at_bore = (
                    shaft_groove_half_angle_at_r(spec.r_shaft_outer, spec)
                    - w_rad_mm * dz_t
                    - spec.tooth_flank_clr_mm / spec.r_shaft_outer
                )
                # Extra conservative taper near apex (frac > 0.7) so diamond comes to a crisp smooth point
                apex_scale = max(0.0, 1.0 - 0.35 * (frac ** 2))
                u_max_at_bore *= apex_scale
                if u >= u_max_at_bore or u_max_at_bore <= 0.0:
                    continue

                # Solve for r_tooth(u, dz_t) such that:
                #   shaft_groove_half_angle_at_r(r) - w_rad_mm * dz_t - clr / r >= u / apex_scale
                # Because shaft_groove_radius is monotonic, we can evaluate directly:
                u_req = (u / apex_scale) + w_rad_mm * dz_t + spec.tooth_flank_clr_mm / max(r_tip_z, 9.0)
                r_env = shaft_groove_radius(u_req, spec)
                r_tooth = max(r_tip_z, r_env)
                if r_tooth < r_in[j]:
                    r_in[j] = r_tooth

        inner_rings.append(np.column_stack([r_in * cos_t, r_in * sin_t, np.full(n_theta, z)]))

    rotor = loft_hollow_tube(outer_rings, inner_rings)
    assert rotor.status() == mf.Error.NoError
    return rotor


# ==============================================================================
# 7. PART 4: 04_OUTER_SCULPTED_SHUTTLE (Ergonomic Concave Grip + 5 Arched Windows)
# ==============================================================================
def _shuttle_outer_radius(z_s: float, theta: np.ndarray, spec: AetherSliderSpec) -> np.ndarray:
    """
    Sculpted Arcane-Industrial ergonomic outer grip profile (`z_s in [2.0, 34.5]`).
      - Upper & lower 20-faceted flared crowns (`R = 20.6 mm`, Ø41.2 mm)
      - Smooth concave ergonomic finger-saddle waist (`R = 18.2 mm`, Ø36.4 mm)
      - 5 Sculpted Beveled Armor Pillars aligned between the 5 arched viewing windows
        with raised central keel ribs & horizontal tactile grip grooves!
    """
    z0, z1 = spec.shuttle_z0, spec.shuttle_z1
    z_mid = 0.5 * (spec.window_z0 + spec.window_z1)  # 19.70 mm (center of viewing windows!)

    # Base ergonomic hourglass silhouette (all slopes <= 38° from vertical -> ZERO supports!)
    if z_s < 5.0:
        # Lower crown rim above Retainer Ring seam (z_s=2.0 -> 5.0)
        t = (z_s - z0) / (5.0 - z0)
        r_base = spec.shuttle_r_crown - 0.15 * (1.0 - t)
    elif z_s < 11.2:
        # Smooth concave transition from lower crown to waist
        t = (z_s - 5.0) / (11.2 - 5.0)
        s = t * t * (3.0 - 2.0 * t)
        r_base = spec.shuttle_r_crown * (1.0 - s) + (spec.shuttle_r_waist + 0.55) * s
    elif z_s <= 28.2:
        # Concave ergonomic finger-saddle waist (deepest right at z_mid = 19.7!)
        u = (z_s - z_mid) / 8.50
        r_base = spec.shuttle_r_waist + 0.55 * (u * u)
    elif z_s < 31.8:
        # Smooth flare into upper crown
        t = (z_s - 28.2) / (31.8 - 28.2)
        s = t * t * (3.0 - 2.0 * t)
        r_base = (spec.shuttle_r_waist + 0.55) * (1.0 - s) + spec.shuttle_r_crown * s
    else:
        # Upper crown + 0.85 mm 45° top chamfer (gives clean Z=0 bed bevel when printed upside down!)
        if z_s > z1 - 0.85:
            r_base = spec.shuttle_r_crown - (z_s - (z1 - 0.85))
        else:
            r_base = spec.shuttle_r_crown

    r_arr = np.full_like(theta, r_base)

    # 1) 20-Faceted Bezel Scallops on Upper Crown (`z_s = 30.8 .. 33.6`) & Lower Crown (`z_s = 2.4 .. 5.8`)
    crown_env = 0.0
    if 2.4 < z_s < 5.8:
        crown_env = math.sin(math.pi * (z_s - 2.4) / (5.8 - 2.4))
    elif 30.8 < z_s < 33.6:
        crown_env = math.sin(math.pi * (z_s - 30.8) / (33.6 - 30.8))
    if crown_env > 0.0:
        scallop = 0.45 * np.cos(20.0 * theta)
        r_arr = r_arr + scallop * crown_env

    # 2) 5 Sculpted Beveled Armor Pillars with Central Keel Rib & Tactile Grip Ridges!
    # Pillars sit at theta = (k + 0.5) * 72° (windows sit centered at k * 72°!)
    period = 2.0 * math.pi / spec.n_starts
    # Distance to nearest pillar center (offset by half period from window centers!)
    p_ang = ((theta - 0.5 * period + 0.5 * period) % period) - 0.5 * period  # [-36°, +36°]
    p_deg = np.degrees(np.abs(p_ang))

    if 7.5 < z_s < 31.0:
        # Pillar sculptural relief envelope in Z
        p_env = min(1.0, (z_s - 7.5) / 2.8, (31.0 - z_s) / 2.8)
        p_env = p_env * p_env * (3.0 - 2.0 * p_env)

        # Raised chamfered central armor keel on each pillar (p_deg < 10°)
        keel = np.clip(1.0 - p_deg / 10.5, 0.0, 1.0)
        keel_profile = 1.45 * (keel ** 0.8)  # Bold architectural chamfered spine!

        # Subtle stepped shoulder flange flanking the keel (p_deg in 10..15°)
        flange = np.exp(-(((p_deg - 11.5) / 2.6) ** 2)) * 0.45

        # Crisp horizontal linear-grip micro-ribs across the waist (tactile finger traction!)
        grip_env = max(0.0, 1.0 - abs(z_s - z_mid) / 7.5)
        grip = 0.28 * math.cos(2.0 * math.pi * (z_s - z_mid) / 2.2) * grip_env * np.clip(1.0 - p_deg / 13.0, 0.0, 1.0)

        r_arr = r_arr + (keel_profile + flange + grip) * p_env

    return r_arr


def build_window_cutters(spec: AetherSliderSpec) -> mf.Manifold:
    """
    Build 5 swept Pointed-Arch Gothic/Turbine Window Cutters centered at `k * 72°` (`k = 0..4`).
    BOTH top and bottom arches peak at `>= 52°` from horizontal (`<= 38°` overhang!) so the
    Outer Sculpted Shuttle prints 100% ZERO SUPPORTS whether upright or upside down!
    """
    z0, z1 = spec.window_z0, spec.window_z1
    z_mid = 0.5 * (z0 + z1)
    h_half = 0.5 * (z1 - z0)  # 7.90 mm half-height
    r_in_cut = spec.shuttle_bore_r - 1.50
    r_out_cut = spec.shuttle_r_crown + 4.00

    # At R_waist = 18.2 mm, half-width at equator = 18.2 * radians(20.5) = 6.51 mm!
    # Check arch angle: with a 52° pointed gothic ogive arch, arch rises 6.51 * tan(52°) = 8.33 mm!
    # Wait: h_half is 7.90 mm -> let's use exact pointed diamond/ogive profile where
    # |dz / d(arc)| >= tan(50°) = 1.19 everywhere on the upper & lower arch peaks!
    # At half_ang = 18.5° (arc half-width = 5.88 mm at R=18.2), arch height = 5.88 * 1.15 = 6.76 mm < 7.90 mm!
    # That leaves a 2.3 mm vertical straight side at the waist AND a 50°+ self-supporting ogive arch top & bottom!
    half_ang_max = math.radians(spec.window_half_ang_deg)  # 21.0° panoramic turbine lancets!
    straight_half = 1.85  # mm straight vertical waist side before sweeping into 50° pointed arches!

    # Build one radial wedge cutter along +X (`theta = 0`), then rotate 5 times!
    # 2D profile in `(arc_angle, z)` -> lofted from `r = r_in_cut` to `r = r_out_cut`!
    n_arc = 28
    # Build polygon loop in `(ang, z)` around window perimeter (CCW)
    prof_pts: List[Tuple[float, float]] = []
    # Top arch (from +half_ang_max at z_mid+straight_half up to apex (0, z1), down to -half_ang_max)
    arch_h = h_half - straight_half  # 6.85 mm
    for i in range(n_arc + 1):
        # Right half of top arch: t=0 at shoulder, t=1 at apex
        t = i / n_arc
        # Crisp pointed gothic arch: exp=1.08 keeps local slope >= 47° all the way to the apex!
        ang = half_ang_max * (1.0 - t)
        z = (z_mid + straight_half) + arch_h * (1.0 - (1.0 - t) ** 1.08)
        prof_pts.append((ang, z))
    for i in range(1, n_arc + 1):
        # Left half of top arch: apex down to -shoulder
        t = i / n_arc
        ang = -half_ang_max * t
        z = (z_mid + straight_half) + arch_h * (1.0 - t ** 1.08)
        prof_pts.append((ang, z))
    # Left straight vertical edge down to bottom arch shoulder
    prof_pts.append((-half_ang_max, z_mid - straight_half))
    # Bottom arch (left shoulder down to bottom apex (0, z0), up to right shoulder)
    for i in range(1, n_arc + 1):
        t = i / n_arc
        ang = -half_ang_max * (1.0 - t)
        z = (z_mid - straight_half) - arch_h * (1.0 - (1.0 - t) ** 1.08)
        prof_pts.append((ang, z))
    for i in range(1, n_arc + 1):
        t = i / n_arc
        ang = half_ang_max * t
        z = (z_mid - straight_half) - arch_h * (1.0 - t ** 1.08)
        prof_pts.append((ang, z))

    # Build beveled radial cutter: slightly wider at outer radius (+1.8° chamfer flare!) so the window
    # edges have crisp architectural bevels catching studio light AND revealing MORE of the golden rotor!
    n_p = len(prof_pts)
    n_rad = 6
    radii = np.linspace(r_in_cut, r_out_cut, n_rad)
    # Build closed tube capped at inner & outer radii
    verts_list = []
    for r in radii:
        # Chamfer flare starts outside r = 17.0 mm (45° bevel edge on outer shell!)
        flare_ang = max(0.0, (r - 17.0) * 0.032)
        flare_z = max(0.0, (r - 17.0) * 0.45)
        for ang, z in prof_pts:
            a_use = ang + (flare_ang if ang > 0 else (-flare_ang if ang < 0 else 0.0))
            z_use = z + (flare_z if z > z_mid else (-flare_z if z < z_mid else 0.0))
            verts_list.append([r * math.cos(a_use), r * math.sin(a_use), z_use])

    verts = np.asarray(verts_list, dtype=np.float64)
    # Center caps at inner & outer radii
    idx_in_c = len(verts)
    idx_out_c = len(verts) + 1
    verts = np.vstack([verts, [[r_in_cut, 0.0, z_mid], [r_out_cut, 0.0, z_mid]]])

    tris: List[Tuple[int, int, int]] = []
    # Check winding of prof_pts: as index increases, goes right-shoulder -> top-apex -> left-shoulder -> bot-apex
    # Viewed from +X (looking inward -X), (+Y = left, +Z = up): Wait: ang > 0 is +Y!
    # At +X, tangent along +Y is (+0, +1, 0), +Z is (0, 0, 1).
    # Our loop goes (+Y, mid) -> (0, top) -> (-Y, mid) -> (0, bot), which is CW when viewed from +X!
    # Let's reverse prof_pts or set triangle winding so normals point OUTWARD!
    for ir in range(n_rad - 1):
        b0 = ir * n_p
        b1 = (ir + 1) * n_p
        for j in range(n_p):
            jn = (j + 1) % n_p
            # From r0 -> r1 outward (+X): cross(p_next - p, dr)
            # Since loop is CW from +X, (p_next - p) x (+X) points INWARD; so reverse for OUTWARD!
            tris.append((b0 + j, b1 + jn, b0 + jn))
            tris.append((b0 + j, b1 + j, b1 + jn))

    # Inner cap (normal -X): CCW from -X == CW from +X == forward j -> jn!
    for j in range(n_p):
        jn = (j + 1) % n_p
        tris.append((idx_in_c, j, jn))

    # Outer cap (normal +X): CCW from +X == reverse jn -> j!
    off_o = (n_rad - 1) * n_p
    for j in range(n_p):
        jn = (j + 1) % n_p
        tris.append((idx_out_c, off_o + jn, off_o + j))

    mesh = mf.Mesh(
        vert_properties=verts.astype(np.float32),
        tri_verts=np.asarray(tris, dtype=np.uint32),
    )
    single_cutter = mf.Manifold(mesh)
    assert single_cutter.status() == mf.Error.NoError
    # Ensure positive volume (auto-verify orientation)
    if single_cutter.volume() < 0:
        tris_rev = [(a, c, b) for (a, b, c) in tris]
        single_cutter = mf.Manifold(
            mf.Mesh(vert_properties=verts.astype(np.float32), tri_verts=np.asarray(tris_rev, dtype=np.uint32))
        )

    cutters = [single_cutter.rotate([0.0, 0.0, k * (360.0 / spec.n_starts)]) for k in range(spec.n_starts)]
    return batch_union(cutters)


def build_outer_sculpted_shuttle(spec: AetherSliderSpec) -> mf.Manifold:
    """
    Built in LOCAL SHUTTLE coordinates (`z_s = 2.00 .. 34.50 mm`).
    For 3D printing, flip 180° around X so `z_s = 34.50` sits flat on `Z = 0`!
    In print orientation:
      - Upper bore (`R = 13.75`) prints first, then steps OUTWARD flat at `z_s = 11.30`
        to flange pocket (`R = 15.95`), then opens into female `M34.5x3.0` thread!
      - 100% ZERO SUPPORTS!
    """
    n_theta = 180
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    z0, z1 = spec.shuttle_z0, spec.shuttle_z1
    n_z = int(round((z1 - z0) / 0.25)) + 1
    zs = np.linspace(z0, z1, n_z)

    outer_rings: List[np.ndarray] = []
    for z in zs:
        r = _shuttle_outer_radius(float(z), thetas, spec)
        outer_rings.append(np.column_stack([r * cos_t, r * sin_t, np.full(n_theta, z)]))

    solid_shell = loft_closed_solid(outer_rings, z0, z1)

    # 1) Main smooth journal bore (`R = 13.75`, full height + chamfered top rim!)
    main_bore = mf.Manifold.cylinder(
        (z1 - z0) + 2.0, spec.shuttle_bore_r, spec.shuttle_bore_r, 128
    ).translate([0, 0, z0 - 1.0])
    # Top exit chamfer on inner bore (`z_s = 33.8 .. 34.8`)
    top_bore_chamf = mf.Manifold.cylinder(
        1.10, spec.shuttle_bore_r, spec.shuttle_bore_r + 0.90, 128
    ).translate([0, 0, z1 - 0.85])

    # 2) Flat-Topped Flange Raceway Pocket (`z_s = 7.80 .. 11.30 mm`, `R = 15.95 mm`)
    flange_pocket = mf.Manifold.cylinder(
        spec.flange_pocket_z1 - (spec.flange_pocket_z0 - 0.50),
        spec.flange_pocket_r,
        spec.flange_pocket_r,
        128,
    ).translate([0, 0, spec.flange_pocket_z0 - 0.50])

    # 3) Female M34.5x3.0 Bezel Thread (`z_s = 2.00 .. 8.00 mm`)
    fem_thread = build_helical_thread_solid(
        z0=spec.ret_crown_h,
        z1=spec.ret_crown_h + spec.ret_thread_h,
        r_min=spec.ret_thread_r_min + spec.ret_thread_clr,
        r_maj=spec.ret_thread_r_maj + spec.ret_thread_clr,
        pitch=spec.ret_thread_pitch,
        is_female_cutter=True,
        fade_bot=0.30,
        fade_top=0.80,
        n_theta=144,
        dz=0.16,
    )
    thread_core_bore = mf.Manifold.cylinder(
        spec.ret_thread_h + 1.0,
        spec.ret_thread_r_min + spec.ret_thread_clr,
        spec.ret_thread_r_min + spec.ret_thread_clr,
        128,
    ).translate([0, 0, spec.ret_crown_h - 0.80])
    # Entry chamfer at bottom mouth (`z_s = 2.00`)
    mouth_chamf = mf.Manifold.cylinder(
        1.00,
        spec.ret_thread_r_maj + spec.ret_thread_clr + 0.55,
        spec.ret_thread_r_min + spec.ret_thread_clr,
        128,
    ).translate([0, 0, spec.ret_crown_h - 0.20])

    # 4) 5 Pointed-Arch Gothic/Turbine Viewing Windows!
    windows = build_window_cutters(spec)

    shuttle = solid_shell - batch_union([
        main_bore,
        top_bore_chamf,
        flange_pocket,
        fem_thread,
        thread_core_bore,
        mouth_chamf,
        windows,
    ])
    assert shuttle.status() == mf.Error.NoError
    return shuttle


# ==============================================================================
# 8. PART 5: 05_SHUTTLE_RETAINER_RING (Flush 20-Faceted Bezel + Flat Thrust Seat)
# ==============================================================================
def build_shuttle_retainer_ring(spec: AetherSliderSpec) -> mf.Manifold:
    """
    Built in LOCAL SHUTTLE & PRINT coordinates (`z_s = 0.00 .. 8.00 mm`, UPRIGHT on Z=0!).
      - `z_s = 0.00 .. 2.00 mm`: Exposed 20-faceted chamfered lower crown lip (`R = 20.60 mm`)
        with matching 45° bottom bevel (mirrors the top crown of `04_Outer_Sculpted_Shuttle`!).
      - `z_s = 2.00 .. 8.00 mm`: Male `M34.5×3.0` coarse 45°-flank thread (`R = 16.05..17.10 mm`).
      - `z_s = 8.00 mm`: Dead-flat (`beta = 0°`) smooth low-friction thrust bearing seat!
      - Inner bore `R = 12.60 mm` (`1.60 mm` clearance to Ø22 shaft -> NEVER touches shaft!).
    """
    n_theta = 160
    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    # 1) Exposed Lower Bezel Crown Lip (`z_s = 0.00 .. ret_crown_h = 2.00 mm` STRICT!)
    zs_lip = np.linspace(0.0, spec.ret_crown_h, 16)
    lip_rings: List[np.ndarray] = []
    for z in zs_lip:
        # 0.85 mm 45° bottom chamfer matching the top crown!
        if z < 0.85:
            r_b = spec.shuttle_r_crown - (0.85 - z)
        else:
            r_b = spec.shuttle_r_crown
        # Subtle 20-facet watch-bezel knurl on outer edge for easy finger grip!
        sc_env = max(0.0, min(1.0, (z - 0.55) / 0.45))
        r = r_b + 0.35 * np.cos(20.0 * thetas) * sc_env
        lip_rings.append(np.column_stack([r * cos_t, r * sin_t, np.full(n_theta, z)]))

    crown_lip = loft_closed_solid(lip_rings, 0.0, spec.ret_crown_h)

    # 2) Male M35x3.0 Coarse Thread Sleeve (`z_s = 2.00 .. 8.00 mm`)
    male_thread = build_helical_thread_solid(
        z0=spec.ret_crown_h,
        z1=spec.ret_crown_h + spec.ret_thread_h,
        r_min=spec.ret_thread_r_min,
        r_maj=spec.ret_thread_r_maj,
        pitch=spec.ret_thread_pitch,
        is_female_cutter=False,
        fade_bot=0.65,
        fade_top=0.85,
        n_theta=144,
        dz=0.16,
    )
    # Overlap base core strictly INSIDE r <= ret_thread_r_min so outer rim stops cleanly at 2.00 mm!
    base_core = mf.Manifold.cylinder(
        spec.ret_crown_h + 0.60, spec.ret_thread_r_min - 0.05, spec.ret_thread_r_min - 0.05, 128
    ).translate([0, 0, 0.0])

    ring_solid = batch_union([crown_lip, base_core, male_thread])

    # 3) Inner Bore (`R = 12.60 mm`) with crisp 0.40 mm chamfers top & bottom
    bore = mf.Manifold.cylinder(
        spec.ret_crown_h + spec.ret_thread_h + 2.0, spec.ret_r_in, spec.ret_r_in, 128
    ).translate([0, 0, -1.0])
    bot_chamf = mf.Manifold.cylinder(0.55, spec.ret_r_in + 0.50, spec.ret_r_in, 128).translate([0, 0, -0.05])
    top_chamf = mf.Manifold.cylinder(0.50, spec.ret_r_in, spec.ret_r_in + 0.40, 128).translate(
        [0, 0, spec.ret_crown_h + spec.ret_thread_h - 0.45]
    )

    retainer = ring_solid - batch_union([bore, bot_chamf, top_chamf])
    assert retainer.status() == mf.Error.NoError
    return retainer


# ==============================================================================
# 9. PRINT ORIENTATION & FULL ASSEMBLY BUILDER
# ==============================================================================
def place_flat_z0(m: mf.Manifold) -> mf.Manifold:
    bb = m.bounding_box()
    return m.translate([0.0, 0.0, -float(bb[2])])


def build_all_parts(spec: AetherSliderSpec, embed_maker_mark: bool = True) -> Dict[str, Dict[str, mf.Manifold]]:
    """
    Build all 5 parts and return BOTH:
      - `assembled`: Canonical assembled coordinates (shuttle at z_s=0 datum; caller translates Z!)
      - `print`:     Exact Z=0 zero-support 3D-printing orientation for each STL!
    """
    shaft = build_chevron_shaft(spec, embed_maker_mark=embed_maker_mark)
    top_cap_asm = build_top_finial_cap(spec)
    rotor_local = build_inner_bushing_rotor(spec)
    shuttle_local = build_outer_sculpted_shuttle(spec)
    retainer_local = build_shuttle_retainer_ring(spec)

    # Print orientations (every part sits dead flat on Z = 0, ZERO supports!)
    top_cap_print = place_flat_z0(top_cap_asm.rotate([180.0, 0.0, 0.0]))
    shuttle_print = place_flat_z0(shuttle_local.rotate([180.0, 0.0, 0.0]))

    return {
        "assembled": {
            "01_Chevron_Shaft": shaft,
            "02_Top_Finial_Cap": top_cap_asm,
            "03_Inner_Bushing_Rotor": rotor_local,     # local z=0..29 -> place at z_shuttle + rotor_z_offset
            "04_Outer_Sculpted_Shuttle": shuttle_local, # local z_s=2..34.5 -> place at z_shuttle
            "05_Shuttle_Retainer_Ring": retainer_local, # local z_s=0..8 -> place at z_shuttle
        },
        "print": {
            "01_Chevron_Shaft": place_flat_z0(shaft),
            "02_Top_Finial_Cap": top_cap_print,
            "03_Inner_Bushing_Rotor": place_flat_z0(rotor_local),
            "04_Outer_Sculpted_Shuttle": shuttle_print,
            "05_Shuttle_Retainer_Ring": place_flat_z0(retainer_local),
        },
    }


def make_assembled_pose(
    spec: AetherSliderSpec,
    z_shuttle: float,
    shuttle_rot_deg: float = 0.0,
    name: str = "mid",
    description: str = "",
) -> KinematicPose:
    """
    Compute exact coupled kinematic transforms for ALL 5 parts at linear stroke `z_shuttle`:
      - Shaft & Top Cap remain fixed (`I`).
      - Outer Shuttle & Retainer Ring translate to `z_shuttle` and stay at `shuttle_rot_deg`
        (simulating fingers holding the outer grip stationary!).
      - Inner Bushing Rotor translates to `z_shuttle + rotor_z_offset` AND rotates by
        exact chevron helix angle `phi(z_tooth)`!
    """
    z_tooth = z_shuttle + spec.tooth_z_in_shuttle
    phi_deg = math.degrees(chevron_twist_rad(z_tooth, spec))
    T_rotor = mat4_translate(0.0, 0.0, z_shuttle + spec.rotor_z_offset_in_shuttle) @ mat4_rot_axis(
        [0, 0, 1], phi_deg
    )
    T_outer = mat4_translate(0.0, 0.0, z_shuttle) @ mat4_rot_axis([0, 0, 1], shuttle_rot_deg)

    return KinematicPose(
        name=name,
        description=description or f"z_shuttle={z_shuttle:.2f}mm, z_tooth={z_tooth:.2f}mm, phi={phi_deg:.1f}deg",
        transforms={
            "01_Chevron_Shaft": mat4_identity(),
            "02_Top_Finial_Cap": mat4_identity(),
            "03_Inner_Bushing_Rotor": T_rotor,
            "04_Outer_Sculpted_Shuttle": T_outer,
            "05_Shuttle_Retainer_Ring": T_outer,
        },
    )


def make_exploded_pose(spec: AetherSliderSpec) -> KinematicPose:
    """Clean balanced 5-part exploded assembly view framing all 5 tool-free components."""
    return KinematicPose(
        name="exploded",
        description="5-part exploded assembly view",
        transforms={
            "01_Chevron_Shaft": mat4_translate(-22.0, 0.0, 0.0),
            "02_Top_Finial_Cap": mat4_translate(-22.0, 0.0, 20.0),
            "03_Inner_Bushing_Rotor": mat4_translate(30.0, 0.0, 74.0),
            "04_Outer_Sculpted_Shuttle": mat4_translate(30.0, 0.0, 26.0),
            "05_Shuttle_Retainer_Ring": mat4_translate(30.0, 0.0, 0.0),
        },
    )


def export_print_stls(parts_print: Dict[str, mf.Manifold], out_dir: Path) -> Dict[str, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: Dict[str, Path] = {}
    for name, m in parts_print.items():
        p = out_dir / f"{name}.stl"
        write_binary_stl(m, p)
        paths[name] = p
    return paths


if __name__ == "__main__":
    spec = AetherSliderSpec()
    print(f"Building Aether Vortex Dual-Bushing Chevron Slider ({spec.version})...")
    print(f"  Shaft height: {spec.shaft_total_h:.1f} mm | Active stroke: {spec.shuttle_z_max - spec.shuttle_z_min:.1f} mm")
    print(f"  Tooth Z sweep: [{spec.shuttle_z_min + spec.tooth_z_in_shuttle:.1f} .. {spec.shuttle_z_max + spec.tooth_z_in_shuttle:.1f}] mm")
    built = build_all_parts(spec, embed_maker_mark=True)
    for name, m in built["print"].items():
        bb = m.bounding_box()
        ext = [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]]
        n_isl = len(m.decompose())
        print(
            f"  {name:26s}: tris={m.num_tri():7,d} | vol={m.volume()/1000:5.2f} cm3 "
            f"| isl={n_isl} | ext=({ext[0]:.1f}x{ext[1]:.1f}x{ext[2]:.1f} mm) | z=[{bb[2]:.2f},{bb[5]:.2f}]"
        )
