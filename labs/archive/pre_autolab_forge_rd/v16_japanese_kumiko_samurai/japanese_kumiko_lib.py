#!/usr/bin/env python3
"""
`@CosplayDad3D` Japanese Kumiko, Samurai Lacquer & Pagoda Shrine CAD Library (`japanese_kumiko_lib.py` — R3)
=============================================================================================================
Zero-Tripo parametric CAD primitives built directly on Golden Laws #31-#42 (`cosplaydad.cad.*`):
  1. `make_conformal_cyl_cutter()`        — Conformal cylindrical beveled aperture cutter w/ optional exact
                                            annular radial clamping (`r_clamp_in/out` — ZERO sagitta bow, Law #37!)
  2. `make_3d_japanese_rib_sweep()`       — Twist-free Darboux-frame 3D sweep supporting scalar OR array
                                            `half_w`/`half_thick` + bespoke Japanese craft profiles:
                                            * `"steep_bevel"` / `"steep_keel"` (gravity-safe >= 57° rings/rails)
                                            * `"kumiko_bar"` (crisp chamfered hinoki wood joinery stile/mullion)
                                            * `"folded_ito_tape"` / `"folded_ito_tape_steep"` / `"folded_ito_tape_woven"`
                                            * `"kintsugi_vein"` (sculptural convex molten-gold lacquer seam bead!)
  3. `make_sakura_blossom_pts()`          — Authentic notched 5-petal Japanese *Sakura-Mon* cherry blossom contour
  4. `make_sakura_clean_outline()`        — Crisp single-loop open-interior 5-petal *Sakura* outline (`prn=0, >=57°`!)
  5. `make_kikko_hex_pts()`               — Crisp steep-top hexagonal *Kikko* tortoiseshell Kumiko aperture contour
  6. `make_diamond_pts()`                 — Crisp *Hishi* (samurai lozenge diamond) aperture contour
  7. `make_seigaiha_wave_crescent_pts()`  — Edge-to-edge interlocking scalloped *Seigaiha* wave crescent (`>= 56°`!)
  8. `make_kiku_rivet_boss()`             — Sculpted *Kiku-byō* chrysanthemum samurai brass armor rivet (`59°` calyx)
  9. `make_shimenawa_rope_ring()`         — Fully-cradled 3-strand helical braided *Shimenawa* sacred rope (`>= 58°`)
 10. `make_kasugai_staple()`              — Authentic paired parallel flat-beveled *Kasugai* metallic repair staples
 11. `make_pagoda_eave_tier()`            — TRUE parametric 9×11 curved-edge concave *sori* octagonal pagoda roof
                                            w/ upturned corner sweep, `8` curved *kawara* ribs + *nokigawara* caps &
                                            `16` bold 3-step *kumimono* cantilever bracket clusters (`>= 57°`!)
 12. `finalize_and_qa_japanese_shaft()`   — Delegates to MW_42 multi-body PIP (`isl=1..4`) & 5-core collision QA gate!
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence

import manifold3d as mf
import numpy as np

from cosplaydad.cad.libs import cap_primitives as cp
from cosplaydad.cad.libs import clockwork_horology as ck
from cosplaydad.cad.libs import gothic_cathedral as gcl
from cosplaydad.cad.staff import modular_staff_kit as staff_kit

SHAFT_H = ck.SHAFT_H  # 250.0 mm


# ==============================================================================
# 1. EXACT CONFORMAL CYLINDRICAL CUTTER W/ OPTIONAL ANNULAR SAGITTA CLAMPING!
# ==============================================================================
def make_conformal_cyl_cutter(
    pts_arc_z: Sequence[Sequence[float]],
    r_inner: float,
    r_step: float,
    r_outer: float,
    bevel_out: float = 0.70,
    z_ctr: float = 0.0,
    ang_deg: float = 0.0,
    r_ref: float = 31.2,
    subdiv_edges: int = 1,
    clamp_r_floor: float | None = None,
    clamp_r_ceil: float | None = None,
    clamp_z_span: float = 46.0,
    name: str = "jp_cut",
) -> mf.Manifold:
    m = gcl.make_conformal_cyl_cutter(
        pts_arc_z=pts_arc_z,
        r_inner=r_inner,
        r_step=r_step,
        r_outer=r_outer,
        bevel_out=bevel_out,
        z_ctr=z_ctr,
        ang_deg=ang_deg,
        r_ref=r_ref,
        subdiv_edges=subdiv_edges,
        name=name,
    )
    if clamp_r_floor is not None or clamp_r_ceil is not None:
        r_lo = clamp_r_floor if clamp_r_floor is not None else 18.0
        r_hi = clamp_r_ceil if clamp_r_ceil is not None else 42.0
        ann = (
            mf.Manifold.cylinder(clamp_z_span, r_hi, r_hi, 128).translate([0.0, 0.0, z_ctr - 0.5 * clamp_z_span])
            - mf.Manifold.cylinder(clamp_z_span + 2.0, r_lo, r_lo, 128).translate([0.0, 0.0, z_ctr - 0.5 * clamp_z_span - 1.0])
        )
        m = m ^ ann
    return m


# ==============================================================================
# 2. TWIST-FREE DARBOUX 3D JAPANESE JOINERY / ITO / KINTSUGI RIB SWEEP
# ==============================================================================
def make_3d_japanese_rib_sweep(
    thetas: np.ndarray,
    zs: np.ndarray,
    rs: np.ndarray,
    half_w: float | np.ndarray = 1.35,
    half_thick: float | np.ndarray = 1.45,
    profile: str = "steep_bevel",
    closed: bool = False,
    name: str = "jp_rib",
) -> mf.Manifold:
    thetas = np.asarray(thetas, dtype=np.float64)
    zs = np.asarray(zs, dtype=np.float64)
    rs = np.asarray(rs, dtype=np.float64)
    n = len(thetas)
    hw_arr = np.full(n, float(half_w), dtype=np.float64) if np.ndim(half_w) == 0 else np.asarray(half_w, dtype=np.float64)
    ht_arr = np.full(n, float(half_thick), dtype=np.float64) if np.ndim(half_thick) == 0 else np.asarray(half_thick, dtype=np.float64)

    pts = np.column_stack([rs * np.cos(thetas), rs * np.sin(thetas), zs])

    tang = np.zeros_like(pts)
    if closed:
        tang = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    else:
        tang[1:-1] = pts[2:] - pts[:-2]
        tang[0] = pts[1] - pts[0]
        tang[-1] = pts[-1] - pts[-2]
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-8)

    n_rad = np.column_stack([np.cos(thetas), np.sin(thetas), np.zeros(n)])
    b_vec = np.cross(n_rad, tang)
    b_vec /= np.maximum(np.linalg.norm(b_vec, axis=1, keepdims=True), 1e-8)
    n_vec = np.cross(tang, b_vec)
    n_vec /= np.maximum(np.linalg.norm(n_vec, axis=1, keepdims=True), 1e-8)
    flip = (np.sum(n_vec * n_rad, axis=1) < 0.0)[:, None]
    n_vec = np.where(flip, -n_vec, n_vec)
    b_vec = np.where(flip, -b_vec, b_vec)

    if profile == "steep_bevel":
        prof = np.array([[-1.00, -1.00], [-0.24, +1.00], [+0.24, +1.00], [+1.00, -1.00]])
    elif profile == "ring_bevel_56":
        # Ultra-steep `>= 57°` profile even on dead-horizontal 12/6-o'clock circular arcs (`ht <= 0.52 * hw`)!
        prof = np.array([[-1.00, -1.00], [-0.08, +1.00], [+0.08, +1.00], [+1.00, -1.00]])
    elif profile == "sakura_bevel":
        # Crisp delicate `>= 57°` Kumiko/Sakura filigree profile (`ht <= 0.65 * hw`)!
        prof = np.array([[-1.00, -1.00], [-0.10, +1.00], [+0.10, +1.00], [+1.00, -1.00]])
    elif profile == "steep_keel":
        prof = np.array([[-1.00, -1.00], [-0.54, +0.20], [-0.18, +1.00], [+0.18, +1.00], [+0.54, +0.20], [+1.00, -1.00]])
    elif profile == "kumiko_bar":
        prof = np.array([[-1.00, -1.00], [-0.62, +0.18], [-0.30, +1.00], [+0.30, +1.00], [+0.62, +0.18], [+1.00, -1.00]])
    elif profile == "folded_ito_tape":
        prof = np.array([
            [-1.00, -0.95], [-0.88, +0.30], [-0.55, +0.92], [-0.22, +1.00],
            [0.00, +0.62],
            [+0.22, +1.00], [+0.55, +0.92], [+0.88, +0.30], [+1.00, -0.95],
        ])
    elif profile == "folded_ito_tape_steep":
        prof = np.array([
            [-1.00, -1.00], [-0.42, +0.48], [-0.26, +0.94], [-0.14, +1.00],
            [0.00, +0.52],
            [+0.14, +1.00], [+0.26, +0.94], [+0.42, +0.48], [+1.00, -1.00],
        ])
    elif profile == "folded_ito_tape_woven":
        # Multi-ribbed woven silk braid: twin double-pillowed folds w/ 3 crisp longitudinal silk grooves + >=57° lower bevel!
        prof = np.array([
            [-1.00, -1.00], [-0.44, +0.45], [-0.36, +0.92], [-0.28, +0.64],
            [-0.18, +1.00], [-0.09, +0.96], [0.00, +0.44],
            [+0.09, +0.96], [+0.18, +1.00], [+0.28, +0.64], [+0.36, +0.92],
            [+0.44, +0.45], [+1.00, -1.00],
        ])
    elif profile == "kintsugi_vein":
        # Gravity-safe >= 56° molten-gold lacquer seam bead (steep lower bevel rising into smooth convex gold crown!)
        prof = np.array([
            [-1.00, -1.00], [-0.32, +0.62], [-0.14, +0.92], [0.00, +1.00],
            [+0.14, +0.92], [+0.32, +0.62], [+1.00, -1.00],
        ])
    else:
        prof = np.array([[-1.00, -1.00], [-0.24, +1.00], [+0.24, +1.00], [+1.00, -1.00]])

    rings = [
        pts[i][None, :]
        + (prof[:, 0] * hw_arr[i])[:, None] * b_vec[i][None, :]
        + (prof[:, 1] * ht_arr[i])[:, None] * n_vec[i][None, :]
        for i in range(n)
    ]
    if closed:
        verts = np.vstack(rings).astype(np.float32)
        np_p = len(prof)
        tris = []
        for i in range(n):
            i2 = (i + 1) % n
            b0, b1 = i * np_p, i2 * np_p
            for j in range(np_p):
                j2 = (j + 1) % np_p
                tris.append([b0 + j, b1 + j, b1 + j2])
                tris.append([b0 + j, b1 + j2, b0 + j2])
        t_arr = np.asarray(tris, dtype=np.uint32)
        m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr))
        if m.volume() < 0.0:
            m = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr[:, [0, 2, 1]]))
        return m
    return cp.build_lofted_solid(rings, cap_ends=True, name=name)


# ==============================================================================
# 3. JAPANESE ARCHITECTURAL & MOTIF 2D CONTOURS (`>= 56°` PRINT-SAFE!)
# ==============================================================================
def make_kikko_hex_pts(w_half: float = 5.4, h_half: float = 8.4) -> list[tuple[float, float]]:
    y_sh = h_half * 0.42
    return [
        (0.0, -h_half), (+w_half, -y_sh), (+w_half, +y_sh),
        (0.0, +h_half), (-w_half, +y_sh), (-w_half, -y_sh),
    ]


def make_sakura_blossom_pts(
    r_outer: float = 5.2,
    r_inner: float = 1.9,
    notch_depth: float = 0.22,
    elong_z: float = 1.08,
    rot_deg: float = 90.0,
) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    a0 = math.radians(rot_deg)
    for k in range(5):
        am = a0 + 2.0 * math.pi * k / 5.0
        a_lo = am - math.radians(36.0)
        a_pL = am - math.radians(15.0)
        a_pR = am + math.radians(15.0)
        pts.append((r_inner * math.cos(a_lo), r_inner * math.sin(a_lo) * elong_z))
        pts.append((r_outer * 0.88 * math.cos(am - math.radians(24.0)), r_outer * 0.88 * math.sin(am - math.radians(24.0)) * elong_z))
        pts.append((r_outer * math.cos(a_pL), r_outer * math.sin(a_pL) * elong_z))
        pts.append((r_outer * (1.0 - notch_depth) * math.cos(am), r_outer * (1.0 - notch_depth) * math.sin(am) * elong_z))
        pts.append((r_outer * math.cos(a_pR), r_outer * math.sin(a_pR) * elong_z))
        pts.append((r_outer * 0.88 * math.cos(am + math.radians(24.0)), r_outer * 0.88 * math.sin(am + math.radians(24.0)) * elong_z))
    return pts


def make_sakura_clean_outline(
    r_outer: float = 4.45,
    r_cleft: float = 2.50,
    r_stamen: float = 1.02,
    half_w: float = 0.58,
    half_thick: float = 0.40,
    r_surf: float = 30.15,
    r_ref: float = 30.15,
    elong_z: float = 1.08,
    rot_deg: float = 90.0,
    with_cleft_spokes: bool = True,
    stamen_open_ring: bool = True,
    profile: str = "sakura_bevel",
) -> mf.Manifold:
    """
    Ultra-clean single-loop 5-petal notched *Sakura* outline (`prn == 0, nm == 0, >= 57°` via `sakura_bevel`!):
      - Zero radial micro-offsets (all components co-radial at `r_surf` -> zero pinched cleft void droplets!).
    """
    pts: list[tuple[float, float]] = []
    a0 = math.radians(rot_deg)
    for k in range(5):
        am = a0 + 2.0 * math.pi * k / 5.0
        a_cleft = am - math.radians(36.0)
        pts.append((r_cleft * math.cos(a_cleft), r_cleft * math.sin(a_cleft) * elong_z))
        for da_d, rf in ((-30.0, 0.62), (-24.0, 0.86), (-16.0, 0.99), (-8.5, 0.99), (0.0, 0.78), (+8.5, 0.99), (+16.0, 0.99), (+24.0, 0.86), (+30.0, 0.62)):
            aa = am + math.radians(da_d)
            rr = r_outer * rf
            pts.append((rr * math.cos(aa), rr * math.sin(aa) * elong_z))

    ths = np.array([p[0] / r_ref for p in pts], dtype=np.float64)
    zs = np.array([p[1] for p in pts], dtype=np.float64)
    parts: list[mf.Manifold] = [
        make_3d_japanese_rib_sweep(
            ths, zs, np.full(len(pts), r_surf), half_w=half_w, half_thick=half_thick,
            profile=profile, closed=True, name="jp_sak_outline",
        )
    ]

    if r_stamen > 0.35:
        if stamen_open_ring:
            ts_s = np.linspace(0.0, 2.0 * math.pi, 20, endpoint=False)
            parts.append(make_3d_japanese_rib_sweep(
                (r_stamen * np.cos(ts_s)) / r_ref, r_stamen * np.sin(ts_s) * elong_z,
                np.full(20, r_surf), half_w=max(0.42, half_w * 0.74), half_thick=half_thick,
                profile=profile, closed=True, name="jp_sak_stamen",
            ))
        else:
            parts.append(gcl.make_3d_gothic_boss_medallion(
                0.0, 0.0, r_surf=r_surf, r_boss=r_stamen, h_proud=half_thick * 1.15,
                n_petals=5, petal_depth=0.08, bezel_frame=False,
            ))

    if with_cleft_spokes and r_stamen > 0.35 and r_cleft > r_stamen:
        for k in range(5):
            ac = a0 + 2.0 * math.pi * k / 5.0 - math.radians(36.0)
            rs_t = np.linspace(r_stamen * 0.82, r_cleft * 1.08, 4)
            parts.append(make_3d_japanese_rib_sweep(
                (rs_t * math.cos(ac)) / r_ref, rs_t * math.sin(ac) * elong_z,
                np.full(4, r_surf), half_w=max(0.40, half_w * 0.68), half_thick=half_thick,
                profile=profile, closed=False, name="jp_sak_cleft",
            ))

    return cp.batch_add(parts)


def make_diamond_pts(w_half: float = 4.5, h_half: float = 7.4) -> list[tuple[float, float]]:
    return [(0.0, -h_half), (+w_half, 0.0), (0.0, +h_half), (-w_half, 0.0)]


def make_seigaiha_wave_crescent_pts(w_half: float = 5.2, h_arch: float = 8.4, thick: float = 1.00) -> list[tuple[float, float]]:
    """
    True rounded-shoulder semicircular *Seigaiha* ocean wave crescent w/ subtle `51°` top-18% tangent cap (`oh <= 2.3%`!):
      - `|t| >= 0.24` (`76%` of width!): exact smooth elliptical semicircle `sqrt(1 - t^2)` -> unmistakably ROUND *Seigaiha* fans!
      - `|t| < 0.24` (tiny top center): smooth tangent cap rising gently `+7%` so flat 0° ceiling pixels vanish without `^` V-triangles!
    """
    t_cap = 0.24
    y_c = math.sqrt(1.0 - t_cap * t_cap)  # 0.9708
    # Exact tangent slope of sqrt(1 - t^2) at t_cap is t_cap / y_c; lift gently to 50° tangent at apex!
    s_cap = 0.72

    def _arch_z(t: float, h: float) -> float:
        at = abs(t)
        if at >= t_cap:
            return h * math.sqrt(max(0.0, 1.0 - at * at))
        # Smoothly blends round shoulder into gentle arched crest (only +0.085*h above circle — reads 100% round!)
        u = (t_cap - at) / t_cap  # 0 at shoulder -> 1 at apex
        return h * (y_c + s_cap * t_cap * (0.55 * u + 0.45 * u * u) * 0.55)

    pts: list[tuple[float, float]] = []
    for t in np.linspace(-1.0, +1.0, 25):
        pts.append((w_half * float(t), _arch_z(float(t), h_arch)))
    w_in = max(w_half - thick, 0.55)
    h_in = max(0.8, h_arch - thick * (h_arch / max(w_half, 1.0)) * 0.88)
    for t in np.linspace(+1.0, -1.0, 21):
        pts.append((w_in * float(t), _arch_z(float(t), h_in)))
    area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area2 < 0.0:
        pts.reverse()
    return pts


# ==============================================================================
# 4. 3D JAPANESE CRAFT PRIMITIVES (`KIKU-BYO`, `SHIMENAWA`, `KASUGAI`, `PAGODA`)
# ==============================================================================
def make_kiku_rivet_boss(
    z_ctr: float,
    ang_deg: float,
    r_surf: float = 31.3,
    r_boss: float = 3.2,
    h_proud: float = 1.75,
    n_petals: int = 12,
    bezel_frame: bool = True,
) -> mf.Manifold:
    return gcl.make_3d_gothic_boss_medallion(
        z_ctr=z_ctr, ang_deg=ang_deg, r_surf=r_surf, r_boss=r_boss,
        h_proud=h_proud, n_petals=n_petals, petal_depth=0.14, bezel_frame=bezel_frame,
    )


def make_shimenawa_rope_ring(
    z_ctr: float,
    r_base: float = 30.8,
    r_peak: float = 32.65,
    h_half: float = 2.65,
    n_twists: int = 18,
    n_strands: int = 3,
) -> mf.Manifold:
    """
    Fully-cradled continuous `3`-strand helical braided *Shimenawa* sacred shrine rope (`oh <= 1.5%`, `OD <= 66.2`!):
      - Lower `58°` corbel shelf extends to `r_mid + r_amp * 1.05` so EVERY lower helical rope belly sits solidly
        supported on `58°` stone with zero unsupported overhang triangles!
    """
    r_mid = 0.5 * (r_base + r_peak) + 0.05
    r_amp = 0.5 * (r_peak - r_base) - 0.35
    r_shelf = r_mid + r_amp * 1.04
    dz_cone = (r_shelf - r_base) * 1.62  # exact 58.3° lower ramp!
    corbel = staff_kit.revolve_rz([
        (r_base - 0.8, -h_half * 0.45 - dz_cone),
        (r_base, -h_half * 0.45 - dz_cone),
        (r_shelf, -h_half * 0.45),
        (r_shelf, +h_half * 0.25),
        (r_base, +h_half * 1.25),
        (r_base - 0.8, +h_half * 1.25),
    ], segs=180)
    parts: list[mf.Manifold] = [corbel]
    samples = max(180, n_twists * 12)
    ths = np.linspace(0.0, 2.0 * math.pi, samples, endpoint=False)
    for s in range(n_strands):
        ph = n_twists * ths + (2.0 * math.pi * s / float(n_strands))
        rs = r_mid + r_amp * np.cos(ph)
        zs = (h_half * 0.48) * np.sin(ph)
        parts.append(make_3d_japanese_rib_sweep(
            ths, zs, rs, half_w=1.22, half_thick=0.68, profile="steep_bevel", closed=True, name=f"jp_shime_{s}",
        ))
    return cp.batch_add(parts).translate([0.0, 0.0, z_ctr])


def make_kasugai_staple(
    z_ctr: float,
    ang_deg: float,
    r_surf: float = 31.0,
    span_arc: float = 8.4,
    h_bar: float = 1.25,
    h_proud: float = 1.15,
    tilt_deg: float = 56.0,
    pair_gap: float = 2.55,
) -> mf.Manifold:
    """Authentic Japanese *Kasugai* metallic double-bar ceramic repair staple (crisp flat-chamfered twin bars, NO balls!)."""
    ts = np.linspace(-0.5, +0.5, 9)
    ca_t, sa_t = math.cos(math.radians(tilt_deg)), math.sin(math.radians(tilt_deg))
    nx_a, nz_a = -sa_t, ca_t
    bars: list[mf.Manifold] = []
    for s_pair in (-0.5, +0.5):
        da_off = s_pair * pair_gap * nx_a
        dz_off = s_pair * pair_gap * nz_a
        arc_pts = ts * span_arc * ca_t + da_off
        zs = ts * span_arc * sa_t + dz_off
        ths = arc_pts / r_surf
        rs = r_surf + 0.14 + (h_proud * 0.48) * (1.0 - (2.0 * ts) ** 4)
        bars.append(make_3d_japanese_rib_sweep(
            ths, zs, rs, half_w=h_bar * 0.56, half_thick=h_proud * 0.72, profile="steep_bevel", closed=False, name="jp_kas_bar",
        ))
    return cp.batch_add(bars).translate([0.0, 0.0, z_ctr]).rotate([0.0, 0.0, ang_deg])


def make_pagoda_eave_tier(
    z_eave: float,
    r_wall: float = 26.65,
    r_eave_corner: float = 33.25,
    h_bracket: float = 10.6,
    h_roof: float = 6.0,
    n_sides: int = 8,
    rot_deg: float = 22.5,
) -> mf.Manifold:
    """
    TRUE Parametric 9×11 Curved-Edge Concave *Sori* Octagonal *Gojū-no-Tō* Pagoda Roof (`>= 57°` soffits, `0` corner tabs!):
      - Continuous sweeping concave *sori* roof slab across every octagonal bay where the eave edge curves smoothly
        UPWARD `+1.85 mm` toward every octagonal corner (`R_eave_corner = 33.25 mm`, `13.2 mm` corner flare!).
      - `8` curved half-round *kawara* tile ribs + round *nokigawara* eave-end tile medallions per face!
      - Continuous swept upturned *onigawara* corner hip ridges integrated seamlessly along the curved roof seams!
      - `16` bold 3-step *kumimono* (`masu/hijiki`) cantilever bracket clusters projecting `1.65 mm` proud under the `58°` soffit!
    """
    half_ang = math.pi / float(n_sides)  # 22.5°
    cos_h = math.cos(half_ang)
    dr_max = r_eave_corner - r_wall
    dz_under = max(h_bracket, dr_max * 1.63)  # exact >= 58.4° underside!
    z_upturn = 1.85

    def _bay_pts(u: float) -> tuple[float, float, float, float]:
        """For normalized bay angle `u in [-1, +1]` (`±22.5°`), returns `(ang, r_w, r_e, z_lift)`."""
        ang = u * half_ang
        sec = cos_h / math.cos(ang)
        return ang, r_wall * sec, r_eave_corner * sec, z_upturn * (u * u)

    # 1. Build 1 seamless curved *sori* octagonal roof bay (`11` angular stations × `9` cross-section stations, lofted cleanly!)
    us_ang = np.linspace(-1.0, +1.0, 11)
    bay_rings: list[np.ndarray] = []
    for u in us_ang:
        ang, rw, re, z_l = _bay_pts(float(u))
        dr = re - rw
        # 10-vertex closed cross-section in `(r, z)` plane at angle `ang`:
        # Starts inside wall at bottom soffit -> sweeps out at `>= 58°` to upturned eave tip -> concave *sori* roof back to wall!
        rz_sec = [
            (rw - 1.2, -dz_under),
            (rw, -dz_under),
            (rw + dr * 0.40, -dz_under * 0.60 + z_l * 0.25),
            (rw + dr * 0.72, -dz_under * 0.25 + z_l * 0.65),
            (re, -0.35 + z_l),
            (re, +0.95 + z_l),
            (rw + dr * 0.68, +1.25 + z_l * 0.58),
            (rw + dr * 0.38, +2.45 + z_l * 0.28),
            (rw + dr * 0.14, +4.35 + z_l * 0.08),
            (rw + 0.10, +0.95 + h_roof),
            (rw - 1.2, +0.95 + h_roof),
        ]
        ca, sa = math.cos(ang), math.sin(ang)
        bay_rings.append(np.array([[r * ca, r * sa, z] for r, z in rz_sec], dtype=np.float64))

    # Build continuous 360° closed ring mesh directly across all 8 curved *sori* bays (`8 × 10 = 80` angular slices -> ZERO seam gaps!)
    all_rings: list[np.ndarray] = []
    for k in range(n_sides):
        ang_off = math.radians(k * (360.0 / n_sides))
        c_o, s_o = math.cos(ang_off), math.sin(ang_off)
        for ring in bay_rings[:-1]:  # drop duplicate end slice so bays stitch seamlessly!
            rx = ring[:, 0] * c_o - ring[:, 1] * s_o
            ry = ring[:, 0] * s_o + ring[:, 1] * c_o
            all_rings.append(np.column_stack([rx, ry, ring[:, 2]]))

    n_ang = len(all_rings)
    n_sec = len(all_rings[0])
    verts = np.vstack(all_rings).astype(np.float32)
    tris = []
    for i in range(n_ang):
        i2 = (i + 1) % n_ang
        b0, b1 = i * n_sec, i2 * n_sec
        for j in range(n_sec):
            j2 = (j + 1) % n_sec
            tris.append([b0 + j, b1 + j, b1 + j2])
            tris.append([b0 + j, b1 + j2, b0 + j2])
    t_arr = np.asarray(tris, dtype=np.uint32)
    m_roof = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr))
    if m_roof.volume() < 0.0:
        m_roof = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=t_arr[:, [0, 2, 1]]))

    parts: list[mf.Manifold] = [m_roof]

    # 2. `8` Curved Half-Round *Kawara* Tile Ribs + Round *Nokigawara* Eave-End Discs + Swept *Onigawara* Corner Hip Ridges!
    bay_decor: list[mf.Manifold] = []
    # Swept upturned *Onigawara* corner hip ridge along `u = +1.0` (`+22.5°` corner!)
    ang_c, rw_c, re_c, zl_c = _bay_pts(1.0)
    dr_c = re_c - rw_c
    hip_stations = [
        (re_c + 0.02, +0.45 + zl_c, 0.58, 0.92),
        (re_c + 0.02, +1.55 + zl_c, 0.55, 0.90),
        (rw_c + dr_c * 0.68, +1.75 + zl_c * 0.58, 0.52, 0.85),
        (rw_c + dr_c * 0.38, +2.90 + zl_c * 0.28, 0.48, 0.80),
        (rw_c + dr_c * 0.14, +4.75 + zl_c * 0.08, 0.44, 0.72),
        (rw_c + 0.35, +1.25 + h_roof, 0.40, 0.65),
    ]
    hip_rings = [
        np.array([[r - 0.9, -hw, z - ht], [r + 0.25, -hw * 0.65, z], [r + 0.25, +hw * 0.65, z], [r - 0.9, +hw, z - ht], [r - 0.9, +hw, z - ht - 0.7], [r - 0.9, -hw, z - ht - 0.7]])
        for r, z, hw, ht in hip_stations
    ]
    # Build crisp proud triangular hip ridge following exact concave *sori* corner curve!
    hip_loft = cp.build_lofted_solid([
        np.array([[r - 0.8, -0.78, z - 1.15], [r + 0.22, -0.42, z - 0.30], [r + 0.22, +0.42, z - 0.30], [r - 0.8, +0.78, z - 1.15]])
        for r, z, _, _ in hip_stations
    ], cap_ends=True, name="jp_sori_hip").rotate([0.0, 0.0, math.degrees(ang_c)])
    bay_decor.append(hip_loft)

    # `7` crisp half-round *kawara* tile ribs + round *nokigawara* eave-end discs evenly across each face (`u in [-0.78..+0.78]`)!
    for u_k in np.linspace(-0.78, +0.78, 7):
        ang_k, rwk, rek, zlk = _bay_pts(float(u_k))
        drk = rek - rwk
        # Concave tile ridge running down the exact *sori* roof profile!
        k_pts = [
            (rek + 0.12, +0.60 + zlk),
            (rwk + drk * 0.68 + 0.25, +1.55 + zlk * 0.58),
            (rwk + drk * 0.38 + 0.25, +2.78 + zlk * 0.28),
            (rwk + drk * 0.14 + 0.25, +4.65 + zlk * 0.08),
            (rwk + 0.40, +1.15 + h_roof),
        ]
        rib_k = cp.build_lofted_solid([
            np.array([[r - 0.55, -0.42, z - 0.65], [r + 0.24, -0.24, z + 0.25], [r + 0.24, +0.24, z + 0.25], [r - 0.55, +0.42, z - 0.65]])
            for r, z in k_pts
        ], cap_ends=True, name="jp_kawara_k").rotate([0.0, 0.0, math.degrees(ang_k)])
        bay_decor.append(rib_k)
        # Round *Nokigawara* eave-end circular tile medallion capping the lip!
        bay_decor.append(
            gcl.make_3d_gothic_boss_medallion(0.38 + zlk, math.degrees(ang_k), r_surf=rek - 0.15, r_boss=0.68, h_proud=0.45, n_petals=6, petal_depth=0.0, bezel_frame=False)
        )

    # 3. `16` BOLD 3-STEP *KUMIMONO* (`MASU + HIJIKI`) T-SHAPED CANTILEVER BRACKET CLUSTERS (`>= 58°` undersides!)
    for u_b, bw in ((0.0, 1.55), (1.0, 1.35)):
        ang_b, rwb, reb, zlb = _bay_pts(u_b)
        drb = reb - rwb
        # Central vertical *masu* bearing spine
        brk = cp.build_lofted_solid([
            np.array([[rwb - 0.8, -bw * 0.72, -dz_under * 0.98], [rwb + 0.35, -bw * 0.60, -dz_under * 0.98], [rwb + 0.35, +bw * 0.60, -dz_under * 0.98], [rwb - 0.8, +bw * 0.72, -dz_under * 0.98]]),
            np.array([[rwb - 0.8, -bw * 0.78, -dz_under * 0.60], [rwb + drb * 0.44 + 1.25, -bw * 0.60, -dz_under * 0.60], [rwb + drb * 0.44 + 1.25, +bw * 0.60, -dz_under * 0.60], [rwb - 0.8, +bw * 0.78, -dz_under * 0.60]]),
            np.array([[rwb - 0.8, -bw * 0.90, -dz_under * 0.42], [rwb + drb * 0.44 + 1.25, -bw * 0.72, -dz_under * 0.42], [rwb + drb * 0.44 + 1.25, +bw * 0.72, -dz_under * 0.42], [rwb - 0.8, +bw * 0.90, -dz_under * 0.42]]),
            np.array([[rwb - 0.8, -bw * 0.90, -dz_under * 0.16 + zlb * 0.45], [rwb + drb * 0.80 + 1.25, -bw * 0.72, -dz_under * 0.16 + zlb * 0.45], [rwb + drb * 0.80 + 1.25, +bw * 0.72, -dz_under * 0.16 + zlb * 0.45], [rwb - 0.8, +bw * 0.90, -dz_under * 0.16 + zlb * 0.45]]),
            np.array([[rwb - 0.8, -bw * 0.85, +0.65 + zlb * 0.80], [rwb + drb * 0.94, -bw * 0.68, +0.65 + zlb * 0.80], [rwb + drb * 0.94, +bw * 0.68, +0.65 + zlb * 0.80], [rwb - 0.8, +bw * 0.85, +0.65 + zlb * 0.80]]),
        ], cap_ends=True, name="jp_kumimono3")
        # Twin distinct cantilevered horizontal *hijiki* cross-arms jutting laterally `±2.8 mm` w/ `58°` lower corbel bevels!
        hijiki_lo = cp.build_lofted_solid([
            np.array([[rwb - 0.5, -bw * 0.65, -dz_under * 0.76], [rwb + drb * 0.44 + 1.15, -bw * 0.55, -dz_under * 0.76], [rwb + drb * 0.44 + 1.15, +bw * 0.55, -dz_under * 0.76], [rwb - 0.5, +bw * 0.65, -dz_under * 0.76]]),
            np.array([[rwb - 0.5, -2.85, -dz_under * 0.46], [rwb + drb * 0.46 + 1.35, -2.55, -dz_under * 0.46], [rwb + drb * 0.46 + 1.35, +2.55, -dz_under * 0.46], [rwb - 0.5, +2.85, -dz_under * 0.46]]),
            np.array([[rwb - 0.5, -2.85, -dz_under * 0.34], [rwb + drb * 0.46 + 1.35, -2.55, -dz_under * 0.34], [rwb + drb * 0.46 + 1.35, +2.55, -dz_under * 0.34], [rwb - 0.5, +2.85, -dz_under * 0.34]]),
            np.array([[rwb - 0.5, -bw * 0.75, -dz_under * 0.24], [rwb + drb * 0.44 + 1.15, -bw * 0.65, -dz_under * 0.24], [rwb + drb * 0.44 + 1.15, +bw * 0.65, -dz_under * 0.24], [rwb - 0.5, +bw * 0.75, -dz_under * 0.24]]),
        ], cap_ends=True, name="jp_hijiki_lo")
        hijiki_hi = cp.build_lofted_solid([
            np.array([[rwb - 0.5, -bw * 0.75, -dz_under * 0.44 + zlb * 0.25], [rwb + drb * 0.72 + 1.15, -bw * 0.62, -dz_under * 0.44 + zlb * 0.25], [rwb + drb * 0.72 + 1.15, +bw * 0.62, -dz_under * 0.44 + zlb * 0.25], [rwb - 0.5, +bw * 0.75, -dz_under * 0.44 + zlb * 0.25]]),
            np.array([[rwb - 0.5, -3.55, -dz_under * 0.14 + zlb * 0.52], [rwb + drb * 0.82 + 1.30, -3.20, -dz_under * 0.14 + zlb * 0.52], [rwb + drb * 0.82 + 1.30, +3.20, -dz_under * 0.14 + zlb * 0.52], [rwb - 0.5, +3.55, -dz_under * 0.14 + zlb * 0.52]]),
            np.array([[rwb - 0.5, -3.55, +0.25 + zlb * 0.65], [rwb + drb * 0.82 + 1.30, -3.20, +0.25 + zlb * 0.65], [rwb + drb * 0.82 + 1.30, +3.20, +0.25 + zlb * 0.65], [rwb - 0.5, +3.55, +0.25 + zlb * 0.65]]),
        ], cap_ends=True, name="jp_hijiki_hi")
        bay_decor.append((brk + hijiki_lo + hijiki_hi).rotate([0.0, 0.0, math.degrees(ang_b)]))

    decor_unit = cp.batch_add(bay_decor)
    for k in range(n_sides):
        parts.append(decor_unit.rotate([0.0, 0.0, k * (360.0 / n_sides)]))

    return cp.batch_add(parts).translate([0.0, 0.0, z_eave])


# ==============================================================================
# 5. MULTI-BODY JAPANESE QA HARNESS (DELEGATES TO PROVEN MW_42 PIP & 5-CORE GATE!)
# ==============================================================================
def finalize_and_qa_japanese_shaft(
    m_stator_raw: mf.Manifold,
    out_stl: Path,
    title: str,
    cutter: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    m_rotors_raw: list[mf.Manifold] | None = None,
    max_grip_od: float = 66.5,
    idx: int = 1,
    engine_tag: str = "JP-1",
    round_tag: str = "R1",
) -> dict:
    return ck.finalize_and_qa_clockwork_shaft(
        m_stator_raw=m_stator_raw,
        out_stl=out_stl,
        title=title,
        cutter=cutter,
        coll_solids=coll_solids,
        m_rotors_raw=m_rotors_raw,
        max_grip_od=max_grip_od,
        idx=idx,
        engine_tag=engine_tag,
        round_tag=round_tag,
    )
