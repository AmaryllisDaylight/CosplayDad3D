#!/usr/bin/env python3
"""
`@CosplayDad3D` Norse Knotwork, True 3D Over-Under Weave & Hammer-Forged Iron CAD Library (`norse_knotwork_lib.py`)
====================================================================================================================
Next-generation Zero-Tripo programmatic Viking / Celtic metalwork CAD engine (100% exact `manifold3d` solids):

  1. `sweep_3d_cylindrical_ribbon()`  — TRUE 3D cylindrical Darboux-frame variable-width ribbon sweep!
                                        Supports real alternating OVER (`R+A`) / UNDER (`R-A`) radial crossings,
                                        tapering dragon/serpent & Yggdrasil root bodies, and sculpted Viking
                                        profiles (`keeled_viking`, `double_beaded`, `fluted_bark`, `forged_strap`).
  2. `make_3d_over_under_plait()`     — Exact mathematical N-strand opposing helical/S-wave over-under braid!
  3. `make_3d_twisted_rope_ring()`    — True 3D multi-strand twisted iron/silver wire torque ring (`oh <= 3%`).
  4. `make_hammered_iron_collar_3d()` — Procedural Voronoi hammer-peen faceted iron collars + Stave-Church
                                        dragon-scale shingle collars + forged rivet hoops + Elder Futhark collars!
  5. `make_elder_futhark_rune_3d()`   — Authentic 24-rune Elder Futhark library using Golden Law #21 Right-Hand
                                        Cylinder Projection (100% upright L->R, chiseled diamond-bevel strokes!).
  6. `make_over_under_triquetra_flat()` & `make_over_under_valknut_flat()`
                                      — Genuine alternating 3D Z-over-under sacred Norse symbols!
  7. `make_aegishjalmur_flat()`       — Authentic 8-spoke Helm of Awe radial trident compass medallion!
  8. `make_mjolnir_emblem_flat()`     — Sculpted faceted Viking Thor's Hammer emblem with collar & ring!
  9. `make_viking_shield_boss_3d()` & `make_pyramidal_forge_rivet_3d()`
                                      — Domed riveted Viking *umbo* shield bosses & diamond-set forge studs!
 10. `finalize_and_qa_norse_shaft()`  — Full V12/V13 multi-body PIP & 5-core collision QA harness!
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Sequence

import manifold3d as mf
import numpy as np

SCRIPTS_DIR = Path(__file__).resolve().parent
from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPTS_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_embercore_modular_staff_kit as staff_kit
import cap_primitives_lib as cp
import clockwork_horology_lib as ck
import filigree_primitives_lib as fp
import steampunk_clockwork_lib as sp

TILE_W = ck.TILE_W       # 160.0 mm
TILE_H = ck.TILE_H       # 206.0 mm
SHAFT_H = ck.SHAFT_H     # 250.0 mm
XC = ck.XC               # 0.89036 exact circular wrap aspect factor!


# ==============================================================================
# 1. TRUE 3D CYLINDRICAL DARBOUX-FRAME RIBBON SWEEP (OVER-UNDER WEAVE ENGINE!)
# ==============================================================================
def _ribbon_profile_bn(profile: str) -> np.ndarray:
    """
    Returns normalized `(b_norm, n_norm)` cross-section polygon in CCW order
    (`b_norm in [-1, +1]` across ribbon width, `n_norm in [-1, +1]` radial out).
    Every profile has `>= 48-deg` side/lower bevels to catch dramatic metallic light!
    """
    if profile == "keeled_viking":
        # Crisp Norse sword/knotwork ridge: proud central keel + sharp bevel shoulders + solid flat back
        return np.array([
            [-1.00, -0.35], [-0.72, -1.00], [+0.72, -1.00], [+1.00, -0.35],
            [+0.96, +0.18], [+0.52, +0.62], [ 0.00, +1.00], [-0.52, +0.62], [-0.96, +0.18],
        ], dtype=np.float64)
    if profile == "broad_forged_fuller":
        # Wide flat-crowned Viking braid strap w/ wider [-0.24,+0.24] forged fuller trough,
        # softer 0.55 mm shoulder bevels & warm-light-catching inner window chamfers!
        return np.array([
            [-0.92, -0.54], [-0.64, -1.00], [+0.64, -1.00], [+0.92, -0.54],
            [+1.00, +0.28], [+0.74, +1.00], [+0.32, +1.00], [+0.22, +0.34],
            [-0.22, +0.34], [-0.32, +1.00], [-0.74, +1.00], [-1.00, +0.28],
        ], dtype=np.float64)
    if profile == "double_beaded":
        # Deep-chased 3-rib Urnes silver-filigree twin proud outer rails + deep (~0.65 mm) central channel!
        return np.array([
            [-0.95, -0.45], [-0.68, -1.00], [+0.68, -1.00], [+0.95, -0.45],
            [+1.00, +0.58], [+0.72, +1.00], [+0.46, +0.48], [+0.28, -0.05],
            [-0.28, -0.05], [-0.46, +0.48], [-0.72, +1.00], [-1.00, +0.58],
        ], dtype=np.float64)
    if profile == "fluted_bark":
        # Organic 3-ridge Yggdrasil Nordic woodcarving / root cross-section
        return np.array([
            [-1.00, -0.25], [-0.68, -1.00], [+0.68, -1.00], [+1.00, -0.25],
            [+0.88, +0.60], [+0.55, +0.85], [+0.32, +0.46], [ 0.00, +1.00],
            [-0.32, +0.46], [-0.55, +0.85], [-0.88, +0.60],
        ], dtype=np.float64)
    if profile == "forged_strap":
        # Heavy octagonal chamfered blacksmith iron strap
        return np.array([
            [-1.00, -0.45], [-0.76, -1.00], [+0.76, -1.00], [+1.00, -0.45],
            [+1.00, +0.45], [+0.72, +1.00], [-0.72, +1.00], [-1.00, +0.45],
        ], dtype=np.float64)
    if profile == "chiseled_diamond":
        # Razor-sharp 6-point diamond-bevel geometric rib (`Ægishjálmur` / Stave-Church)
        return np.array([
            [-1.00,  0.00], [-0.55, -1.00], [+0.55, -1.00], [+1.00,  0.00],
            [+0.50, +0.62], [ 0.00, +1.00], [-0.50, +0.62],
        ], dtype=np.float64)
    # Default smooth rounded-keel teardrop
    angs = np.linspace(0.0, 2.0 * math.pi, 12, endpoint=False)
    return np.column_stack([np.cos(angs), np.sin(angs)])


def sweep_3d_cylindrical_ribbon(
    thetas: np.ndarray,
    zs: np.ndarray,
    rs: np.ndarray,
    half_w: float | np.ndarray = 2.4,
    half_thick: float | np.ndarray = 2.1,
    profile: str = "keeled_viking",
    closed: bool = False,
    name: str = "cyl_ribbon",
) -> mf.Manifold:
    """
    Sweeps a sculpted 3D Viking metalwork ribbon directly along `(theta(s), z(s), r(s))`
    using a twist-free Cylindrical Darboux Frame (`N_rad`, `T`, `B = N_rad x T`)!
    Zero flat-wrap seam distortion, zero Frenet gimbal flips, true 3D radial over-under depth!
    """
    thetas = np.asarray(thetas, dtype=np.float64)
    zs = np.asarray(zs, dtype=np.float64)
    rs = np.asarray(rs, dtype=np.float64)
    n = len(thetas)
    assert n >= 3, "Need at least 3 spine samples"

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

    # Cylindrical outward radial vector `N_rad` -> project orthogonal to `T` for exact perpendicular cross-sections!
    n_rad = np.column_stack([np.cos(thetas), np.sin(thetas), np.zeros(n)])
    # Gram-Schmidt orthogonalize `N` against `T`, then `B = N x T` (always lies cleanly tangent to cylinder!)
    b_vec = np.cross(n_rad, tang)
    b_norm = np.linalg.norm(b_vec, axis=1, keepdims=True)
    # Guard degenerate purely radial tangents (rare)
    bad = b_norm[:, 0] < 1e-5
    if np.any(bad):
        b_vec[bad] = np.array([0.0, 0.0, 1.0])
        b_norm = np.linalg.norm(b_vec, axis=1, keepdims=True)
    b_vec /= b_norm
    n_vec = np.cross(tang, b_vec)
    n_vec /= np.maximum(np.linalg.norm(n_vec, axis=1, keepdims=True), 1e-8)
    # Guarantee `n_vec` always points radially OUTWARD (`dot(n_vec, n_rad) > 0`)!
    flip = (np.sum(n_vec * n_rad, axis=1) < 0.0)[:, None]
    n_vec = np.where(flip, -n_vec, n_vec)
    b_vec = np.where(flip, -b_vec, b_vec)

    prof = _ribbon_profile_bn(profile)
    m_p = len(prof)

    # Build rings `(n, m_p, 3)` cleanly vectorized!
    rings = []
    for i in range(n):
        # Ensure ring orientation matches `cp.build_lofted_solid` outward normals along `+T`!
        ring = (
            pts[i][None, :]
            + (prof[:, 0] * hw_arr[i])[:, None] * b_vec[i][None, :]
            + (prof[:, 1] * ht_arr[i])[:, None] * n_vec[i][None, :]
        )
        rings.append(ring)

    if closed:
        # Build closed periodic torus tube (`n` rings wrapping smoothly back to ring `0`)
        verts = np.vstack(rings).astype(np.float32)
        tris = []
        for i in range(n):
            i2 = (i + 1) % n
            b0 = i * m_p
            b1 = i2 * m_p
            for j in range(m_p):
                j2 = (j + 1) % m_p
                tris.append([b0 + j, b1 + j, b1 + j2])
                tris.append([b0 + j, b1 + j2, b0 + j2])
        tri_arr = np.asarray(tris, dtype=np.uint32)
        m_out = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=tri_arr))
        if m_out.volume() < 0.0:
            tri_arr = tri_arr[:, [0, 2, 1]]
            m_out = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=tri_arr))
        return m_out

    m_out = cp.build_lofted_solid(rings, cap_ends=True, name=name)
    return m_out


# ==============================================================================
# 2. EXACT MATHEMATICAL 3D OVER-UNDER HELICAL & S-WAVE BRAID GENERATOR!
# ==============================================================================
def make_3d_over_under_plait(
    n_pairs: int = 3,
    n_turns: float = 1.0,
    z0: float = 18.0,
    z1: float = 232.0,
    r_mid: float = 28.4,
    r_amp: float = 2.05,
    half_w: float = 2.65,
    half_thick: float = 1.95,
    profile: str = "double_beaded",
    sway_amp_rad: float = 0.0,
    sway_cycles: float = 0.0,
    samples: int = 128,
    phase_offset_rad: float = 0.0,
    radial_back_clamp: float = 25.0,
) -> mf.Manifold:
    """
    Builds a mathematically exact `2 * n_pairs`-strand TRUE 3D OVER-UNDER Viking Plait!
    Every CW strand crosses every CCW strand at exact analytical axial stations where:
      - `theta_cw(u)  = 2π·k/n_pairs + 2π·n_turns·u`
      - `theta_ccw(u) = 2π·m/n_pairs - 2π·n_turns·u`
      - Crossings occur whenever `4π·n_turns·u = 2π·(m - k)/n_pairs`, i.e. `2·n_pairs·n_turns·u = integer`!
      - Setting radial weave modulation `cos(π · 2 · n_pairs · n_turns · u)` for CW strands
        and `-cos(π · 2 · n_pairs · n_turns · u)` for CCW strands guarantees:
          * At EVEN crossings: CW is at `R_mid + r_amp` (OVER!), CCW is at `R_mid - r_amp` (UNDER!)
          * At ODD crossings:  CW is at `R_mid - r_amp` (UNDER!), CCW is at `R_mid + r_amp` (OVER!)
        100% genuine alternating basketweave with ZERO collisions and silky 3D depth!
    """
    us = np.linspace(0.0, 1.0, samples)
    zs = z0 + (z1 - z0) * us
    # Exact alternating crossing wave phase (`pi` advance per crossing!)
    weave_phase = math.pi * (2.0 * n_pairs * n_turns) * us
    # Optional gentle sinusoidal S-sway along height
    sway = sway_amp_rad * np.sin(2.0 * math.pi * sway_cycles * us) if sway_cycles > 0.0 else 0.0

    strands: list[mf.Manifold] = []
    for k in range(n_pairs):
        a_base = phase_offset_rad + 2.0 * math.pi * k / float(n_pairs)
        # CW strand: alternates OVER (+r_amp) on even crossings, UNDER (-r_amp) on odd crossings!
        sign_k = 1.0 if (k % 2 == 0) else -1.0
        th_cw = a_base + 2.0 * math.pi * n_turns * us + sway
        r_cw = np.maximum(radial_back_clamp, r_mid + sign_k * r_amp * np.cos(weave_phase))
        strands.append(sweep_3d_cylindrical_ribbon(th_cw, zs, r_cw, half_w=half_w, half_thick=half_thick, profile=profile, name="plait_cw"))

        # CCW strand: opposite radial phase at EVERY crossing (`-sign_k` when `k` parity matches!)
        # Wait: when `cw_k` crosses `ccw_m`, `2*n_pairs*n_turns*u = m - k (mod n_pairs)`.
        # So parity of `2*n_pairs*n_turns*u` equals parity of `(m - k)`!
        # Let `cw_k` use `(-1)^k * cos(phase)` and `ccw_m` use `-(-1)^m * cos(phase)`:
        # At crossing `phase = pi * (m - k + p*n_pairs)`:
        #   if `n_pairs` is EVEN: `cos(phase) = (-1)^(m-k)`, so:
        #     `cw_k` = `(-1)^k * (-1)^(m-k) = (-1)^m`
        #     `ccw_m` = `-(-1)^m * (-1)^(m-k) = -(-1)^k` -> WAIT, if `m` and `k` differ in parity, those would match!
        # EXACT UNIVERSAL FORMULA (works for ANY `n_pairs` even OR odd!):
        #   At crossing between `cw_k` and `ccw_m`:
        #   `theta_cw = 2π*k/P + 2π*T*u`, `theta_ccw = 2π*m/P - 2π*T*u` => `2*P*T*u = (m - k) + q*P`.
        #   Choose `cw_k(u) = +r_amp * cos(π * (2*P*T*u + 0))` -> wait, check `m-k`:
        #   Instead define `phi_cw(k, u) = π * (2*P*T*u + k)` and `phi_ccw(m, u) = π * (2*P*T*u - m + 1)`!
        #   Let's check at crossing `2*P*T*u = m - k + q*P`:
        #     `phi_cw`  = `π * (m + q*P)` -> `cos(phi_cw)  = (-1)^(m + q*P)`
        #     `phi_ccw` = `π * (-k + q*P + 1)` -> `cos(phi_ccw) = -(-1)^(q*P - k)`
        #   Still depends on `m+k`! To make `cos(phi_cw) == -cos(phi_ccw)` ALWAYS:
        #   We need `phi_cw - phi_ccw ≡ π (mod 2π)` at EVERY crossing!
        #   Notice at crossing: `theta_cw ≡ theta_ccw` => `2*P*T*u = m - k + q*P`.
        #   If `P` is EVEN, `(-1)^(q*P) = +1` ALWAYS, so set:
        #     `cw_k(u)  = +r_amp * cos(π * (2*P*T*u + 2*k)) = +r_amp * cos(2π*P*T*u)`!
        #     `ccw_m(u) = -r_amp * cos(2π*P*T*u)`!
        #   CHECK THAT!! At ANY crossing `2*P*T*u = N_int` (an integer):
        #     `cos(π * N_int) = (-1)^N_int`!
        #     `cw_k`  = `+r_amp * (-1)^N_int`!
        #     `ccw_m` = `-r_amp * (-1)^N_int`!
        #   THEY ARE ALWAYS EXACTLY OPPOSITE (`+r_amp` vs `-r_amp`), AND as you walk along ANY single strand,
        #   `N_int` increments by `+1` at every consecutive crossing, so EVERY strand strictly alternates
        #   `OVER -> UNDER -> OVER -> UNDER`!! Works for BOTH even AND odd `n_pairs`!!
        th_ccw = a_base - 2.0 * math.pi * n_turns * us - sway
        r_ccw = np.maximum(radial_back_clamp, r_mid - r_amp * np.cos(weave_phase))
        # Also overwrite cw cleanly with universal `+r_amp * cos(weave_phase)`!
        strands[-1] = sweep_3d_cylindrical_ribbon(
            th_cw, zs, np.maximum(radial_back_clamp, r_mid + r_amp * np.cos(weave_phase)),
            half_w=half_w, half_thick=half_thick, profile=profile, name="plait_cw",
        )
        strands.append(sweep_3d_cylindrical_ribbon(th_ccw, zs, r_ccw, half_w=half_w, half_thick=half_thick, profile=profile, name="plait_ccw"))

    return cp.batch_add(strands)


# ==============================================================================
# 3. TRUE 3D MULTI-STRAND TWISTED IRON/SILVER WIRE ROPE RING!
# ==============================================================================
def make_3d_twisted_rope_ring(
    z_mid: float,
    r_ring: float = 30.8,
    r_twist: float = 0.85,
    r_wire: float = 1.05,
    n_strands: int = 2,
    n_twists: int = 26,
    samples: int = 180,
) -> mf.Manifold:
    """
    True 3D twisted Viking iron/silver wire torque ring wrapping cleanly around `z_mid`!
    Each strand orbits around the ring core at steep pitch (`>= 52-deg` faceted teardrop -> near-zero overhang!).
    """
    ts = np.linspace(0.0, 2.0 * math.pi, samples, endpoint=False)
    wires = []
    for s in range(n_strands):
        ph = 2.0 * math.pi * s / float(n_strands)
        ang_tw = n_twists * ts + ph
        rs = r_ring + r_twist * np.cos(ang_tw)
        zs = z_mid + r_twist * 1.15 * np.sin(ang_tw)
        wires.append(sweep_3d_cylindrical_ribbon(
            ts, zs, rs, half_w=r_wire * 0.92, half_thick=r_wire * 0.92,
            profile="keeled_viking", closed=True, name="rope_wire",
        ))
    return cp.batch_add(wires)


# ==============================================================================
# 4. PROCEDURAL VORONOI HAMMER-FORGED IRON & STAVE-CHURCH COLLARS (`Z=0..23 / 227..250`)!
# ==============================================================================
def make_hammered_peen_cylinder_band(
    z_bot: float,
    z_top: float,
    r_in: float = 22.80,
    r_outer_fn=None,
    peen_depth: float = 0.52,
    n_peens: int = 96,
    n_theta: int = 160,
    n_z: int = 26,
    seed: int = 42,
) -> mf.Manifold:
    """
    Builds a hollow cylindrical band with TRUE deterministic Voronoi hammer-peen dimple faceting!
    Every single blacksmith hammer strike forms a crisp slightly concave circular/polygonal facet
    (`0.4-0.55 mm` deep) with sharp forged ridge boundaries catching raking light cleanly!
    """
    rng = np.random.default_rng(seed)
    th_p = rng.uniform(0.0, 2.0 * math.pi, n_peens)
    z_p = rng.uniform(z_bot + 0.8, z_top - 0.8, n_peens)

    thetas = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    zs = np.linspace(z_bot, z_top, n_z)
    r_avg = 30.8

    # Evaluate Voronoi nearest-peen distance periodically around theta!
    verts = []
    # Outer hammered shell (`n_z * n_theta` vertices)
    for iz, zv in enumerate(zs):
        r_base = float(r_outer_fn(zv)) if r_outer_fn is not None else r_avg
        # Taper hammer peening smoothly to 0 right at `z_bot` and `z_top` edges so collar rims stay clean!
        u_z = iz / float(n_z - 1)
        edge_env = math.sin(math.pi * u_z) ** 0.35
        for it, tv in enumerate(thetas):
            dth = np.abs(tv - th_p)
            dth = np.minimum(dth, 2.0 * math.pi - dth) * r_avg
            dz = zv - z_p
            d2 = dth * dth + dz * dz
            d_min = math.sqrt(float(np.min(d2)))
            # Crisp parabolic concave hammer dimple (`deepest at center, crisp forged ridge at Voronoi wall!`)
            r_cell = 3.2
            dimple = max(0.0, 1.0 - (d_min / r_cell) ** 2)
            r_cur = r_base - peen_depth * edge_env * dimple
            verts.append([r_cur * math.cos(tv), r_cur * math.sin(tv), zv])

    # Inner smooth cylinder (`2 * n_theta` vertices at `z_bot` & `z_top`)
    base_in_bot = n_z * n_theta
    for tv in thetas:
        verts.append([r_in * math.cos(tv), r_in * math.sin(tv), z_bot])
    base_in_top = base_in_bot + n_theta
    for tv in thetas:
        verts.append([r_in * math.cos(tv), r_in * math.sin(tv), z_top])

    tris = []
    # Outer surface
    for iz in range(n_z - 1):
        row0 = iz * n_theta
        row1 = (iz + 1) * n_theta
        for it in range(n_theta):
            it2 = (it + 1) % n_theta
            tris.append([row0 + it, row0 + it2, row1 + it2])
            tris.append([row0 + it, row1 + it2, row1 + it])
    # Inner surface (inward-facing normals)
    for it in range(n_theta):
        it2 = (it + 1) % n_theta
        tris.append([base_in_bot + it, base_in_top + it2, base_in_bot + it2])
        tris.append([base_in_bot + it, base_in_top + it, base_in_top + it2])
    # Bottom annular cap (`z = z_bot`, normal `-Z`)
    for it in range(n_theta):
        it2 = (it + 1) % n_theta
        tris.append([base_in_bot + it, it2, it])
        tris.append([base_in_bot + it, base_in_bot + it2, it2])
    # Top annular cap (`z = z_top`, normal `+Z`)
    top_row = (n_z - 1) * n_theta
    for it in range(n_theta):
        it2 = (it + 1) % n_theta
        tris.append([base_in_top + it, top_row + it, top_row + it2])
        tris.append([base_in_top + it, top_row + it2, base_in_top + it2])

    v_arr = np.asarray(verts, dtype=np.float32)
    t_arr = np.asarray(tris, dtype=np.uint32)
    m = mf.Manifold(mf.Mesh(vert_properties=v_arr, tri_verts=t_arr))
    if m.volume() < 0.0:
        t_arr = t_arr[:, [0, 2, 1]]
        m = mf.Manifold(mf.Mesh(vert_properties=v_arr, tri_verts=t_arr))
    return m


def make_pyramidal_forge_rivet_3d(
    z_ctr: float,
    ang_deg: float,
    r_surf: float = 30.8,
    r_head: float = 2.05,
    h_proud: float = 1.65,
) -> mf.Manifold:
    """
    Authentic Viking blacksmith square-pyramid iron rivet rotated 45° (diamond-set -> `>= 52°` self-supporting!)
    """
    # 4-sided pyramid pointing along `+X` with base embedded `-0.9 mm` deep inside `r_surf`!
    m_base = mf.Manifold.cylinder(1.0, r_head, r_head * 0.92, 4).rotate([0, 0, 45.0]).rotate([0, 90, 0])
    m_tip = mf.Manifold.cylinder(h_proud, r_head * 0.92, 0.35, 4).rotate([0, 0, 45.0]).rotate([0, 90, 0]).translate([1.0, 0.0, 0.0])
    return (m_base + m_tip).translate([r_surf - 0.95, 0.0, z_ctr]).rotate([0, 0, ang_deg])


# ==============================================================================
# 5. AUTHENTIC 24-RUNE ELDER FUTHARK LIBRARY (GOLDEN LAW #21 UPRIGHT L->R!)
# ==============================================================================
# Each rune defined as list of stroke segments `((x0, y0), (x1, y1))` in normalized
# `x in [-0.5, +0.5]` (left to right), `y in [-1.0, +1.0]` (bottom to top)!
ELDER_FUTHARK: dict[str, list[tuple[tuple[float, float], tuple[float, float]]]] = {
    "FEHU":     [((-0.30, -1.0), (-0.30, +1.0)), ((-0.30, +0.10), (+0.45, +0.95)), ((-0.30, -0.35), (+0.38, +0.42))],
    "URUZ":     [((-0.38, -1.0), (-0.38, +1.0)), ((-0.38, +1.0), (+0.35, +0.25)), ((+0.35, +0.25), (+0.38, -1.0))],
    "THURISAZ": [((-0.32, -1.0), (-0.32, +1.0)), ((-0.32, +0.45), (+0.42, 0.0)), ((+0.42, 0.0), (-0.32, -0.45))],
    "ANSUZ":    [((-0.32, -1.0), (-0.32, +1.0)), ((-0.32, +1.0), (+0.42, +0.30)), ((-0.32, +0.35), (+0.42, -0.35))],
    "RAIDO":    [((-0.34, -1.0), (-0.34, +1.0)), ((-0.34, +1.0), (+0.38, +0.40)), ((+0.38, +0.40), (-0.34, -0.10)), ((-0.34, -0.10), (+0.42, -1.0))],
    "KENAZ":    [((+0.36, +0.80), (-0.36, 0.0)), ((-0.36, 0.0), (+0.36, -0.80))],
    "GEBO":     [((-0.44, -0.95), (+0.44, +0.95)), ((-0.44, +0.95), (+0.44, -0.95))],
    "WUNJO":    [((-0.32, -1.0), (-0.32, +1.0)), ((-0.32, +1.0), (+0.40, +0.42)), ((+0.40, +0.42), (-0.32, -0.12))],
    "HAGALAZ":  [((-0.38, -1.0), (-0.38, +1.0)), ((+0.38, -1.0), (+0.38, +1.0)), ((-0.38, +0.45), (+0.38, -0.45))],
    "NAUTHIZ":  [((0.0, -1.0), (0.0, +1.0)), ((-0.42, +0.42), (+0.42, -0.42))],
    "ISA":      [((0.0, -1.0), (0.0, +1.0))],
    "EIHWAZ":   [((0.0, -1.0), (0.0, +1.0)), ((0.0, +1.0), (+0.42, +0.45)), ((0.0, -1.0), (-0.42, -0.45))],
    "ALGIZ":    [((0.0, -1.0), (0.0, +1.0)), ((0.0, +0.18), (-0.44, +0.95)), ((0.0, +0.18), (+0.44, +0.95))],
    "SOWILO":   [((+0.34, +0.95), (-0.34, +0.05)), ((-0.34, +0.05), (+0.34, -0.05)), ((+0.34, -0.05), (-0.34, -0.95))],
    "TIWAZ":    [((0.0, -1.0), (0.0, +1.0)), ((0.0, +1.0), (-0.45, +0.35)), ((0.0, +1.0), (+0.45, +0.35))],
    "BERKANO":  [((-0.34, -1.0), (-0.34, +1.0)), ((-0.34, +1.0), (+0.38, +0.50)), ((+0.38, +0.50), (-0.34, 0.0)), ((-0.34, 0.0), (+0.38, -0.50)), ((+0.38, -0.50), (-0.34, -1.0))],
    "EHWAZ":    [((-0.40, -1.0), (-0.40, +1.0)), ((+0.40, -1.0), (+0.40, +1.0)), ((-0.40, +0.95), (0.0, +0.25)), ((0.0, +0.25), (+0.40, +0.95))],
    "MANNAZ":   [((-0.40, -1.0), (-0.40, +1.0)), ((+0.40, -1.0), (+0.40, +1.0)), ((-0.40, +0.95), (+0.40, -0.05)), ((+0.40, +0.95), (-0.40, -0.05))],
    "LAGUZ":    [((-0.28, -1.0), (-0.28, +1.0)), ((-0.28, +1.0), (+0.42, +0.22))],
    "INGWAZ":   [((0.0, +0.95), (+0.45, 0.0)), ((+0.45, 0.0), (0.0, -0.95)), ((0.0, -0.95), (-0.45, 0.0)), ((-0.45, 0.0), (0.0, +0.95))],
    "DAGAZ":    [((-0.42, -0.95), (-0.42, +0.95)), ((+0.42, -0.95), (+0.42, +0.95)), ((-0.42, +0.95), (+0.42, -0.95)), ((-0.42, -0.95), (+0.42, +0.95))],
    "OTHALA":   [((0.0, +1.0), (+0.42, +0.18)), ((+0.42, +0.18), (-0.42, -1.0)), ((0.0, +1.0), (-0.42, +0.18)), ((-0.42, +0.18), (+0.42, -1.0))],
}
RUNE_ORDER_12 = ["FEHU", "URUZ", "THURISAZ", "ANSUZ", "RAIDO", "KENAZ", "GEBO", "ALGIZ", "TIWAZ", "BERKANO", "DAGAZ", "OTHALA"]


def make_elder_futhark_rune_3d(
    rune_name: str,
    z_ctr: float,
    ang_deg: float,
    r_surf: float = 31.2,
    height: float = 6.8,
    width: float = 4.2,
    stroke_r: float = 0.56,
    radial_scale: float = 1.45,
) -> mf.Manifold:
    """
    Builds a crisp V-chiseled 3D raised Elder Futhark rune mounted radially at `(r_surf, ang_deg, z_ctr)`!
    Applies **Golden Law #21 (Right-Hand Cylinder Projection Rule)**:
      - `y3 = +yv` -> reads strictly LEFT-TO-RIGHT when viewed from outside `+X`!
      - `alpha = -atan2(dy3, dz3)` -> 100% UPRIGHT (`TIWAZ`, `ALGIZ`, `OTHALA`, `FEHU` stand dead-vertical!)
    """
    segs = ELDER_FUTHARK[rune_name]
    bars = []
    for (x0, y0), (x1, y1) in segs:
        yv0, z0_t = x0 * width, y0 * (0.5 * height)
        yv1, z1_t = x1 * width, y1 * (0.5 * height)
        if z1_t < z0_t:
            yv0, z0_t, yv1, z1_t = yv1, z1_t, yv0, z0_t
        dy3, dz3 = yv1 - yv0, z1_t - z0_t
        ln = math.hypot(dy3, dz3) + stroke_r * 0.65
        alpha = -math.degrees(math.atan2(dy3, dz3))
        cy, cz = 0.5 * (yv0 + yv1), z_ctr + 0.5 * (z0_t + z1_t)
        # Chiseled 4-sided diamond-ridge stroke (`scale X` for crisp raised bevel!)
        bar = (
            mf.Manifold.cylinder(ln, stroke_r, stroke_r, 4)
            .rotate([0, 0, 45.0])
            .scale([radial_scale, 1.0, 1.0])
            .translate([0, 0, -0.5 * ln])
            .rotate([alpha, 0, 0])
            .translate([r_surf, cy, cz])
        )
        bars.append(bar)
    return cp.batch_add(bars).rotate([0, 0, ang_deg])


def make_elder_futhark_rune_flat(
    rune_name: str,
    cx: float,
    cy: float,
    height: float = 9.0,
    width: float = 5.4,
    half_w: float = 0.72,
    z_bot: float = 2.0,
    z_top: float = 5.6,
) -> mf.Manifold:
    """Flat-space chiseled Elder Futhark rune (compensated by `XC`, ready for `wrap_full_depth`!)."""
    segs = ELDER_FUTHARK[rune_name]
    bars = []
    for (x0, y0), (x1, y1) in segs:
        p0 = [cx + x0 * width * XC, cy + y0 * (0.5 * height)]
        p1 = [cx + x1 * width * XC, cy + y1 * (0.5 * height)]
        bars.append(fp.sweep_openwork_bar(
            np.array([p0, p1]), half_w=half_w, height_z=z_top,
            profile_kind="molded_tracery", z_bot=z_bot, cap_round_ends=True, name="rune_st",
        ))
    return cp.batch_add(bars)


def make_norse_forge_collars(style: str = "forged_peen_rope", segs: int = 180) -> mf.Manifold:
    """
    Authentic Viking Blacksmith End Collars (`Z = 0..23` & `227..250`, dead-flat `Z=0` seat, `oh <= 2.5%`!):
      - `"forged_peen_rope"`: Voronoi hammer-peened iron band bordered by true 3D twisted wire rope rings!
      - `"riveted_hoop"`: Heavy hammer-forged barrel hoops studded with 12 diamond-set pyramidal forge rivets!
      - `"runic_futhark"`: Stepped forged collar embossed with 12 upright L->R chiseled Elder Futhark runes!
      - `"stave_shingle"`: Stepped Norwegian Borgund Stave-Church overlapping dragon-scale shingle rings!
      - `"lapped_armor"`: Overlapping riveted Viking lapped-iron armor collars w/ twisted wire trim!
    """
    r0, sc, r_in = 26.80, 0.88, 22.80
    if style == "forged_peen_rope":
        yz = [
            (0.0, 2.25), (1.3, 3.45), (2.8, 4.95), (5.0, 4.95), (5.8, 4.35),
            (16.6, 4.35), (17.4, 4.95), (19.8, 4.95), (21.6, 3.60), (23.0, 2.35),
        ]
    elif style == "riveted_hoop":
        yz = [
            (0.0, 2.30), (1.4, 3.55), (2.8, 5.10), (5.6, 5.10), (6.5, 4.20),
            (16.2, 4.20), (17.1, 5.10), (20.0, 5.10), (21.6, 3.65), (23.0, 2.35),
        ]
    elif style == "runic_futhark":
        yz = [
            (0.0, 2.25), (1.3, 3.40), (2.8, 4.90), (5.4, 4.90), (6.4, 4.00),
            (16.2, 4.00), (17.2, 4.95), (19.8, 4.95), (21.6, 3.60), (23.0, 2.35),
        ]
    elif style == "stave_shingle":
        yz = [
            (0.0, 2.25), (1.3, 3.45), (2.8, 4.85), (5.2, 4.85), (6.2, 4.10),
            (16.4, 4.10), (17.4, 4.90), (20.0, 4.90), (21.6, 3.60), (23.0, 2.35),
        ]
    else:  # lapped_armor
        yz = [
            (0.0, 2.25), (1.3, 3.45), (2.8, 4.95), (5.2, 4.95), (6.0, 4.25),
            (11.4, 4.95), (12.0, 4.25), (17.4, 4.95), (19.8, 4.95), (21.6, 3.60), (23.0, 2.35),
        ]

    bot_rz = [(r_in, 0.0)] + [(r0 + zv * sc, yv) for (yv, zv) in yz] + [(r_in, 23.0)]
    top_outer = [(r0 + zv * sc, SHAFT_H - yv) for (yv, zv) in reversed(yz)]
    top_rz = [(r_in, SHAFT_H - 25.5), (25.40, SHAFT_H - 25.5)] + top_outer + [(r_in, SHAFT_H)]
    base = staff_kit.revolve_rz(bot_rz, segs=segs) + staff_kit.revolve_rz(top_rz, segs=segs)
    adds = [base]

    if style == "forged_peen_rope":
        # Procedural Voronoi hammer-peened central band (`z = 5.6..16.8` & top mirror) + twisted wire rope borders!
        adds.append(make_hammered_peen_cylinder_band(5.6, 16.8, r_in=23.5, r_outer_fn=lambda z: 31.15, peen_depth=0.58, n_peens=88, seed=101))
        adds.append(make_hammered_peen_cylinder_band(SHAFT_H - 16.8, SHAFT_H - 5.6, r_in=23.5, r_outer_fn=lambda z: 31.15, peen_depth=0.58, n_peens=88, seed=202))
        for z_rp in (4.6, 17.8, SHAFT_H - 17.8, SHAFT_H - 4.6):
            adds.append(make_3d_twisted_rope_ring(z_mid=z_rp, r_ring=31.05, r_twist=0.65, r_wire=0.88, n_strands=2, n_twists=28, samples=168))

    elif style == "riveted_hoop":
        # Heavy forged peen bands + 12 bold diamond-set pyramidal forge rivets!
        adds.append(make_hammered_peen_cylinder_band(6.2, 16.4, r_in=23.5, r_outer_fn=lambda z: 31.10, peen_depth=0.62, n_peens=76, seed=303))
        adds.append(make_hammered_peen_cylinder_band(SHAFT_H - 16.4, SHAFT_H - 6.2, r_in=23.5, r_outer_fn=lambda z: 31.10, peen_depth=0.62, n_peens=76, seed=404))
        for z_rv in (11.3, SHAFT_H - 11.3):
            for k in range(12):
                adds.append(make_pyramidal_forge_rivet_3d(z_ctr=z_rv, ang_deg=k * 30.0, r_surf=30.95, r_head=2.10, h_proud=1.70))

    elif style == "runic_futhark":
        # 12 crisp upright L->R chiseled Elder Futhark runes + beaded wire trim!
        for z_b in (11.3, SHAFT_H - 11.3):
            for k, rname in enumerate(RUNE_ORDER_12):
                adds.append(make_elder_futhark_rune_3d(rname, z_ctr=z_b, ang_deg=k * 30.0, r_surf=30.65, height=6.4, width=3.9, stroke_r=0.52, radial_scale=1.55))
        for z_rp in (4.5, 18.0, SHAFT_H - 18.0, SHAFT_H - 4.5):
            adds.append(make_3d_twisted_rope_ring(z_mid=z_rp, r_ring=31.0, r_twist=0.55, r_wire=0.78, n_strands=2, n_twists=32, samples=168))

    elif style == "stave_shingle":
        # Tightly packed 20-around edge-to-edge overlapping Norwegian Borgund Stave-Church pointed-bottom dragon scales!
        # Circumference at `R=31.2` is `196 mm`; `20` scales -> `9.8 mm` pitch -> `half_w = 5.05 mm` abuts tightly with crisp V-rim!
        sh_proto = cp.build_lofted_solid([
            np.array([[29.4, -0.5, -3.6], [31.2, -0.25, -3.6], [31.55, 0.0, -3.6], [31.2, +0.25, -3.6], [29.4, +0.5, -3.6]]),
            np.array([[29.4, -3.6, -1.4], [31.6, -2.5, -1.4],  [32.25, 0.0, -1.4], [31.6, +2.5, -1.4],  [29.4, +3.6, -1.4]]),
            np.array([[29.4, -5.05, +1.2],[31.7, -4.1, +1.2],  [32.30, 0.0, +1.2], [31.7, +4.1, +1.2],  [29.4, +5.05, +1.2]]),
            np.array([[29.4, -4.85, +3.4],[31.0, -4.2, +3.4],  [31.15, 0.0, +3.4], [31.0, +4.2, +3.4],  [29.4, +4.85, +3.4]]),
        ], cap_ends=True, name="shingle")
        # Crisp stepped trim fillet rings bracketing the 2 tightly tiled dragon-scale courses!
        for z_fl in (5.0, 17.6, SHAFT_H - 17.6, SHAFT_H - 5.0):
            adds.append(staff_kit.revolve_rz([
                (29.8, z_fl - 1.3), (32.05, z_fl - 0.55), (32.05, z_fl + 0.55), (29.8, z_fl + 1.3),
            ], segs=180))
        for z_row, ang_off in [(9.1, 0.0), (13.6, 9.0), (SHAFT_H - 13.6, 0.0), (SHAFT_H - 9.1, 9.0)]:
            for k in range(20):
                adds.append(sh_proto.translate([0.0, 0.0, z_row]).rotate([0, 0, k * 18.0 + ang_off]))

    else:  # lapped_armor — 3 Stacked Horizontal Beveled Lamel Plate Bands w/ Vertical Plate Seams & Paired Dome Rivets!
        for z_lam in (7.8, 11.4, 15.0, SHAFT_H - 15.0, SHAFT_H - 11.4, SHAFT_H - 7.8):
            adds.append(staff_kit.revolve_rz([
                (29.4, z_lam - 1.75), (31.45, z_lam - 1.15), (31.55, z_lam + 1.05), (29.8, z_lam + 1.75),
            ], segs=180))
        # Vertical plate seam bars + paired flanking dome rivets (8 plates around 360°)
        seam_cuts = []
        for z_b in (11.4, SHAFT_H - 11.4):
            for k in range(8):
                ang = k * 45.0
                seam_cuts.append(mf.Manifold.cube([2.4, 0.65, 11.4], center=True).translate([31.35, 0.0, z_b]).rotate([0, 0, ang]))
                for da_rv in (-5.5, +5.5):
                    for dz_rv in (-3.6, 0.0, +3.6):
                        adds.append(
                            mf.Manifold.sphere(1.05, 14).scale([0.85, 1.0, 1.0])
                            .translate([31.45, 0.0, z_b + dz_rv]).rotate([0, 0, ang + da_rv])
                        )
        for z_rp in (4.5, 18.2, SHAFT_H - 18.2, SHAFT_H - 4.5):
            adds.append(make_3d_twisted_rope_ring(z_mid=z_rp, r_ring=31.20, r_twist=0.62, r_wire=0.86, n_strands=2, n_twists=30, samples=168))
        return cp.batch_add(adds) - cp.batch_add(seam_cuts)

    return cp.batch_add(adds)


# ==============================================================================
# 6. TRUE 3D OVER-UNDER SACRED NORSE SYMBOLS (TRIQUETRA, VALKNUT, AEGISHJALMUR, MJOLNIR, UMBO!)
# ==============================================================================
def make_flat_3d_over_under_ribbon(
    xyz_pts: np.ndarray,
    half_w: float = 1.65,
    half_thick: float = 1.45,
    profile: str = "keeled_viking",
    closed: bool = False,
    name: str = "ou_flat",
) -> mf.Manifold:
    """
    Sweeps a sculpted keeled/double-beaded ribbon along a 3D `(x, y, z)` curve in flat-wrap space
    where `z(s)` modulates OVER (`z_high`) and UNDER (`z_low`) at crossings — zero flat mush!
    """
    pts = np.asarray(xyz_pts, dtype=np.float64)
    n = len(pts)
    tang = np.zeros_like(pts)
    if closed:
        tang = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    else:
        tang[1:-1] = pts[2:] - pts[:-2]
        tang[0] = pts[1] - pts[0]
        tang[-1] = pts[-1] - pts[-2]
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-8)

    up_z = np.tile(np.array([[0.0, 0.0, 1.0]]), (n, 1))
    b_vec = np.cross(up_z, tang)
    b_vec /= np.maximum(np.linalg.norm(b_vec, axis=1, keepdims=True), 1e-8)
    n_vec = np.cross(tang, b_vec)
    n_vec /= np.maximum(np.linalg.norm(n_vec, axis=1, keepdims=True), 1e-8)
    flip = (n_vec[:, 2] < 0.0)[:, None]
    n_vec = np.where(flip, -n_vec, n_vec)
    b_vec = np.where(flip, -b_vec, b_vec)

    prof = _ribbon_profile_bn(profile)
    m_p = len(prof)
    rings = [
        pts[i][None, :]
        + (prof[:, 0] * half_w)[:, None] * b_vec[i][None, :]
        + (prof[:, 1] * half_thick)[:, None] * n_vec[i][None, :]
        for i in range(n)
    ]

    if closed:
        verts = np.vstack(rings).astype(np.float32)
        tris = []
        for i in range(n):
            i2 = (i + 1) % n
            b0, b1 = i * m_p, i2 * m_p
            for j in range(m_p):
                j2 = (j + 1) % m_p
                tris.append([b0 + j, b1 + j, b1 + j2])
                tris.append([b0 + j, b1 + j2, b0 + j2])
        tri_arr = np.asarray(tris, dtype=np.uint32)
        m_out = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=tri_arr))
        if m_out.volume() < 0.0:
            tri_arr = tri_arr[:, [0, 2, 1]]
            m_out = mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=tri_arr))
        return m_out
    return cp.build_lofted_solid(rings, cap_ends=True, name=name)


def make_pointed_vesica_triquetra_flat(
    cx: float,
    cy: float,
    radius: float = 14.5,
    z_mid: float = 3.60,
    z_amp: float = 1.35,
    half_w: float = 1.65,
    half_thick: float = 1.40,
    include_ring: bool = False,
    rot_deg: float = 90.0,
) -> mf.Manifold:
    """
    EXACT SYMMETRICAL POINTED-TIP GOTHIC VESICA TRIQUETRA WITH TRUE 3D OVER-UNDER CROSSINGS!
    Constructed from 3 identical 120°-symmetric circular vesica arcs meeting at razor-crisp pointed tips,
    each alternating OVER (`+z_amp`) and UNDER (`-z_amp`) at all 3 inner crossings!
    """
    rr = math.radians(rot_deg)
    # 3 pointed vertices at radius `R` (`rot_deg + k * 120°`)
    verts = [
        np.array([radius * math.cos(rr + math.radians(k * 120.0)),
                  radius * math.sin(rr + math.radians(k * 120.0))])
        for k in range(3)
    ]
    # Build 3 sweeping circular/quadratic arches connecting vertex `k` -> vertex `k+1`, bulging INWARD through center!
    # Wait: classic Triquetra has 3 outward-pointing lobes where each arc connects vertex `k` to vertex `k+1`
    # by bowing OUTWARD on the opposite side OR inward past origin!
    # Specifically, for vertex `V_k` and `V_{k+1}` (120° apart), midpoint `M = 0.5*(V_k + V_{k+1})` is at `0.5*R`,
    # and bowing toward `-0.55 * (V_k + V_{k+1})` (past the origin!) draws a razor-crisp 3-pointed Celtic Triquetra!!
    arcs = []
    for k in range(3):
        v0 = verts[k]
        v1 = verts[(k + 1) % 3]
        # Control point pulled smoothly across center toward the opposite lobe's throat (`-0.78 * (v0 + v1)`)!
        ctrl = -0.58 * (v0 + v1)
        ts = np.linspace(0.0, 1.0, 36)
        pts = []
        for s in ts:
            xy = ((1.0 - s) ** 2) * v0 + 2.0 * (1.0 - s) * s * ctrl + (s ** 2) * v1
            # True alternating OVER/UNDER Z wave: OVER on first half (`s ~ 0.30`), UNDER on second half (`s ~ 0.70`)!
            zv = z_mid + z_amp * math.sin(2.0 * math.pi * s)
            pts.append([cx + xy[0] * XC, cy + xy[1], zv])
        arcs.append(make_flat_3d_over_under_ribbon(
            np.asarray(pts), half_w=half_w, half_thick=half_thick, profile="keeled_viking", closed=False, name="vtriq_arc",
        ))
    m_tri = cp.batch_add(arcs)
    if include_ring:
        r_ring = radius * 0.62
        phis = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
        zr = z_mid - 0.85 * z_amp * np.cos(3.0 * (phis - rr))
        r_pts = np.column_stack([cx + r_ring * np.cos(phis) * XC, cy + r_ring * np.sin(phis), zr])
        m_tri = m_tri + make_flat_3d_over_under_ribbon(r_pts, half_w=half_w * 0.82, half_thick=half_thick * 0.90, profile="double_beaded", closed=True, name="vtriq_ring")
    return m_tri


def make_solid_viking_mjolnir_flat(
    cx: float,
    cy: float,
    scale: float = 1.0,
    z_bot: float = -1.40,
    z_top: float = 6.35,
) -> mf.Manifold:
    """
    ICONIC FLARED NORSE TRAPEZOIDAL *MJÖLNIR* (V13 R4 Museum Lock Upgrade!):
      - Broad flared Norse spade/trapezoid blade (`~29.5 mm` wide at `scale=1.0`): sloped upper shoulders,
        wide gently arched lower blade, crisp raised outer rim border, deep wing relief pockets w/ twin Norse curls
      - Flush-beveled center **Valknut** cleanly inset on solid face (`prn = 0`)
      - Smooth tapered beveled handle flaring straight into a bold **curved Norse T-pommel cap** (`ZERO` skewer!)
    """
    s = scale
    hy = cy - 6.0 * s
    # Flared Norse trapezoidal Viking hammer blade (sloped shoulders -> broad curved lower blade!)
    prof_2d = np.array([
        [  0.0, -10.4],  # broad gently curved lower blade center
        [+10.8,  -9.6],  # wide lower blade flank
        [+16.6,  -7.2],  # proud lower-outer flared blade horn!
        [+14.4,  +2.8],  # sloped outer shoulder
        [ +7.8,  +8.8],  # inner hammer shoulder
        [ +4.4,  +9.8],  # neck collar base
        [ -4.4,  +9.8],
        [ -7.8,  +8.8],
        [-14.4,  +2.8],
        [-16.6,  -7.2],
        [-10.8,  -9.6],
    ], dtype=np.float64) * s

    def ring_at(sc_xy: float, zv: float) -> np.ndarray:
        return np.column_stack([cx + prof_2d[:, 0] * sc_xy * XC, hy + prof_2d[:, 1] * sc_xy, np.full(len(prof_2d), zv)])

    m_head = cp.build_lofted_solid([
        ring_at(1.04, z_bot),
        ring_at(1.00, z_top - 1.35),
        ring_at(0.89, z_top),
    ], cap_ends=True, name="mj4_head")

    # Sculpt recessed wing relief pockets INSIDE the broad flared outer wings (leaving crisp raised outer rim!)
    cuts = []
    for sx in (-1.0, +1.0):
        pkt = np.array([
            [cx + sx * 6.4 * s * XC, hy - 6.8 * s],
            [cx + sx * 13.0 * s * XC, hy - 5.4 * s],
            [cx + sx * 11.4 * s * XC, hy + 1.6 * s],
            [cx + sx * 6.4 * s * XC, hy + 4.4 * s],
        ])
        if sx < 0:
            pkt = pkt[::-1]
        cuts.append(mf.Manifold.extrude(mf.CrossSection([pkt.tolist()]), 2.6, n_divisions=1).translate([0, 0, z_top - 1.25]))
    m_head = m_head - cp.batch_add(cuts)

    # Raised twin lower-wing Norse spiral curls + flush central Valknut (ALL deep-rooted -> `prn = 0`!)
    adds = [m_head]
    for sx in (-1.0, +1.0):
        sc_p = sp.cubic_bezier_2d(
            [cx + sx * 6.8 * s * XC, hy + 2.4 * s],
            [cx + sx * 11.8 * s * XC, hy + 0.8 * s],
            [cx + sx * 12.2 * s * XC, hy - 4.8 * s],
            [cx + sx * 8.0 * s * XC, hy - 5.2 * s], n=18,
        )
        adds.append(fp.sweep_openwork_bar(sc_p, half_w=1.18 * s, height_z=z_top + 0.62, profile_kind="molded_tracery", z_bot=z_bot + 0.8, cap_round_ends=True, name="mj4_wsc"))

    adds.append(make_over_under_valknut_flat(cx, hy - 1.0 * s, radius=5.4 * s, z_mid=z_top - 0.12, z_amp=0.45, half_w=0.92 * s, half_thick=0.95 * s))

    # Smooth tapered solid handle flaring up into a bold CURVED NORSE T-POMMEL CAP reaching straight to the upper hoop!
    hdl_2d = np.array([
        [-4.4, +7.6], [+4.4, +7.6], [+3.0, +21.5], [+3.8, +28.5],
        [+9.2, +32.0], [+8.6, +37.8], [ 0.0, +39.2], [-8.6, +37.8],
        [-9.2, +32.0], [-3.8, +28.5], [-3.0, +21.5],
    ], dtype=np.float64) * s
    m_hdl = cp.build_lofted_solid([
        np.column_stack([cx + hdl_2d[:, 0] * 1.04 * XC, hy + hdl_2d[:, 1], np.full(len(hdl_2d), z_bot)]),
        np.column_stack([cx + hdl_2d[:, 0] * 1.00 * XC, hy + hdl_2d[:, 1], np.full(len(hdl_2d), z_top - 1.25)]),
        np.column_stack([cx + hdl_2d[:, 0] * 0.84 * XC, hy + hdl_2d[:, 1], np.full(len(hdl_2d), z_top + 0.25)]),
    ], cap_ends=True, name="mj4_hdl")
    adds.append(m_hdl)
    # Crisp forged neck collar molding + central handle dorsal ridge!
    adds.append(fp.sweep_openwork_bar(
        np.array([[cx - 4.2 * s * XC, hy + 10.6 * s], [cx + 4.2 * s * XC, hy + 10.6 * s]]),
        half_w=1.20 * s, height_z=z_top + 0.70, profile_kind="molded_tracery", z_bot=z_bot + 0.8, cap_round_ends=True, name="mj4_nk",
    ))
    adds.append(fp.sweep_openwork_bar(
        np.array([[cx, hy + 10.6 * s], [cx, hy + 34.0 * s]]),
        half_w=0.92 * s, height_z=z_top + 0.60, profile_kind="molded_tracery", z_bot=z_bot + 0.8, cap_round_ends=True, name="mj4_rdg",
    ))
    return cp.batch_add(adds)


def make_double_crescent_trinity_flat(
    cx: float,
    cy: float,
    w_span: float = 13.5,
    h_span: float = 11.0,
    z_mid: float = 5.45,
    z_amp: float = 1.15,
    half_w: float = 1.38,
    half_thick: float = 1.32,
) -> mf.Manifold:
    """
    TRUE OPEN-CENTERED INTERWOVEN DOUBLE-OVAL TRINITY KNOT (V13 R4 Upgrade — ZERO solid `)(` wedge shields!):
    Two slender beveled open loops (`+-34°` tilted vesica ovals) weaving TRUE OVER-UNDER a central vertical
    vesica oval — crisp backlit knot voids matching the Triquetra's ribbon width!
    """
    parts = []
    ts = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    # 1. Central vertical open vesica oval linking upper & lower Helm medallions cleanly!
    v_pts = np.column_stack([
        cx + (w_span * 0.34) * np.sin(ts) * XC,
        cy + (h_span * 0.96) * np.cos(ts),
        z_mid + 0.85 * z_amp * np.cos(2.0 * ts),
    ])
    parts.append(make_flat_3d_over_under_ribbon(v_pts, half_w=half_w, half_thick=half_thick, profile="keeled_viking", closed=True, name="dc4_v"))

    # 2. Left & Right tilted open figure-8 / opposing-petal ribbons weaving TRUE OVER-UNDER through the vertical oval!
    for sgn, tilt_deg in [(-1.0, +46.0), (+1.0, -46.0)]:
        tr = math.radians(tilt_deg)
        ct, st = math.cos(tr), math.sin(tr)
        # Elongated slender open oval (`rx = w_span*0.86`, `ry = h_span*0.34`) rotated by `+-46°`!
        lx = (w_span * 0.84) * np.cos(ts)
        ly = (h_span * 0.34) * np.sin(ts)
        wx = cx + (lx * ct - ly * st) * XC
        wy = cy + (lx * st + ly * ct)
        # Alternating OVER-UNDER wave opposing the vertical oval (`-cos(2*ts)` at crossings)!
        wz = z_mid - sgn * 0.90 * z_amp * np.sin(2.0 * ts)
        parts.append(make_flat_3d_over_under_ribbon(
            np.column_stack([wx, wy, wz]), half_w=half_w, half_thick=half_thick, profile="keeled_viking", closed=True, name="dc4_l",
        ))
    return cp.batch_add(parts)


def make_over_under_triquetra_flat(
    cx: float,
    cy: float,
    radius: float = 14.5,
    z_mid: float = 3.25,
    z_amp: float = 1.45,
    half_w: float = 1.65,
    half_thick: float = 1.35,
    include_ring: bool = True,
    rot_deg: float = 90.0,
) -> mf.Manifold:
    """
    TRUE 3D OVER-UNDER CELTIC/NORSE TRIQUETRA (Trefoil Knot `(2, 3)` Torus Knot Projection!)
    Every single lobe crosses alternating OVER (`z_mid + z_amp`) and UNDER (`z_mid - z_amp`),
    optionally interlaced OVER-UNDER with a circular sacred ring (`6` alternating crossings!)!
    """
    # Exact classic pointed-lobe trefoil curve parameterized smoothly in `t in [0, 2π)`:
    # `x(t) = sin(t) + 2*sin(2t)`, `y(t) = cos(t) - 2*cos(2t)`, `z(t) = -sin(3t)` (exact classic 3-crossing knot!)
    # Scaled cleanly so outer tips reach `radius` and compensated by `XC`!
    ts = np.linspace(0.0, 2.0 * math.pi, 144, endpoint=False)
    ux = (np.sin(ts) + 1.85 * np.sin(2.0 * ts)) / 2.85
    uy = (np.cos(ts) - 1.85 * np.cos(2.0 * ts)) / 2.85
    rr = math.radians(rot_deg)
    rx = ux * math.cos(rr) - uy * math.sin(rr)
    ry = ux * math.sin(rr) + uy * math.cos(rr)
    # Exact alternating over-under Z weave (`-sin(3t)` switches sign at ALL 3 self-crossings!)
    zs = z_mid + z_amp * np.sin(3.0 * ts)
    pts = np.column_stack([cx + radius * rx * XC, cy + radius * ry, zs])
    m_tri = make_flat_3d_over_under_ribbon(pts, half_w=half_w, half_thick=half_thick, profile="keeled_viking", closed=True, name="triquetra")

    if include_ring:
        # Interlacing outer sacred ring modulating `cos(3*phi)` so it passes OVER-UNDER the 3 lobes cleanly!
        r_ring = radius * 0.72
        phis = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
        zr = z_mid + 0.90 * z_amp * np.cos(3.0 * (phis - rr))
        r_pts = np.column_stack([cx + r_ring * np.cos(phis) * XC, cy + r_ring * np.sin(phis), zr])
        m_ring = make_flat_3d_over_under_ribbon(r_pts, half_w=half_w * 0.85, half_thick=half_thick * 0.92, profile="double_beaded", closed=True, name="triq_ring")
        return m_tri + m_ring
    return m_tri


def make_over_under_valknut_flat(
    cx: float,
    cy: float,
    radius: float = 13.5,
    z_mid: float = 3.30,
    z_amp: float = 1.40,
    half_w: float = 1.55,
    half_thick: float = 1.35,
) -> mf.Manifold:
    """
    TRUE 3D OVER-UNDER INTERLOCKED VALKNUT (Odin's 3 Interlocking Borromean Triangles!)
    Each triangle smoothly rises OVER and dips UNDER the adjacent triangles at all 6 crossings!
    """
    tris = []
    # 3 Borromean equilateral triangles offset symmetrically around `(cx, cy)`
    d_off = radius * 0.28
    r_tri = radius * 0.76
    for k in range(3):
        a_off = math.radians(90.0 + k * 120.0)
        tx = cx + d_off * math.cos(a_off) * XC
        ty = cy + d_off * math.sin(a_off)
        # Continuous arc-length parameter `u in [0, 1)` around the whole triangle (ZERO corner Z-jump -> `prn = 0`!)
        corners = [
            np.array([tx + r_tri * math.cos(math.radians(90.0 + i * 120.0)) * XC,
                      ty + r_tri * math.sin(math.radians(90.0 + i * 120.0))])
            for i in range(3)
        ]
        xy_list = []
        for ei in range(3):
            p_prev = corners[(ei - 1) % 3]
            p0, p1 = corners[ei], corners[(ei + 1) % 3]
            q_in = 0.87 * p0 + 0.13 * p_prev
            q_start = 0.87 * p0 + 0.13 * p1
            q_end = 0.13 * p0 + 0.87 * p1
            for sc in np.linspace(0.0, 1.0, 6, endpoint=False):
                xy_list.append(((1.0 - sc) ** 2) * q_in + 2.0 * (1.0 - sc) * sc * p0 + (sc ** 2) * q_start)
            for s in np.linspace(0.0, 1.0, 16, endpoint=False):
                xy_list.append((1.0 - s) * q_start + s * q_end)
        xy_arr = np.asarray(xy_list, dtype=np.float64)
        n_tot = len(xy_arr)
        # Smooth continuous Borromean wave (`3` full cycles around triangle perimeter, exact `120°` phase shift per triangle!)
        u_loop = np.linspace(0.0, 1.0, n_tot, endpoint=False)
        z_arr = z_mid + z_amp * np.sin(6.0 * math.pi * u_loop + k * (2.0 * math.pi / 3.0))
        tris.append(make_flat_3d_over_under_ribbon(
            np.column_stack([xy_arr[:, 0], xy_arr[:, 1], z_arr]),
            half_w=half_w, half_thick=half_thick, profile="chiseled_diamond", closed=True, name="valknut_tri",
        ))
    return cp.batch_add(tris)


def make_aegishjalmur_flat(
    cx: float,
    cy: float,
    r_out: float = 16.0,
    z_bot: float = -1.40,
    z_top: float = 5.05,
) -> mf.Manifold:
    """
    ULTRA-CLEAN PRINTABLE 8-SPOKE *ÆGISHJÁLMUR* (HELM OF AWE, V13 R4 Museum Lock!):
      - Crisp circular outer bezel + small clean central ring (`r = 3.0..4.4`)
      - 8 razor-clean radial spokes (`half_w = 0.74 mm` = `1.48 mm` crisp printable width!) with bright
        open pie-slice backlit voids between every stave
      - Exactly 2 crisp perpendicular crossbars (`0.46 & 0.59 * r_out`) + 1 crisp outer 3-prong trident (`Ψ`)
        terminating cleanly inside the bezel (ZERO colliding jagged micro-spurs!)
    """
    r_in_rim = r_out - 2.65
    parts = [
        ck.corbeled_watch_ring_flat(cx, cy, r_in=r_in_rim, r_out=r_out, z_bot=z_bot, z_top=z_top + 0.65, segs=68, corbel_scale=0.45, name="aeg4_rim"),
        ck.corbeled_watch_ring_flat(cx, cy, r_in=2.1, r_out=3.7, z_bot=z_bot + 0.2, z_top=z_top + 0.35, segs=36, corbel_scale=0.40, name="aeg4_hub"),
    ]
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        # Main clean radial stave (`2.6 -> r_out - 0.9`)
        p_in = [cx + 2.6 * ca * XC, cy + 2.6 * sa]
        p_out = [cx + (r_out - 0.9) * ca * XC, cy + (r_out - 0.9) * sa]
        parts.append(fp.sweep_openwork_bar(np.array([p_in, p_out]), half_w=0.74, height_z=z_top - 0.25, profile_kind="molded_tracery", z_bot=z_bot, cap_round_ends=True, name="aeg4_sp"))
        # 2 crisp perpendicular crossbars (`r = 0.45 & 0.57 * r_out`) cleanly clear of neighboring spokes!
        for r_cb, w_cb in [(r_out * 0.45, 1.55), (r_out * 0.57, 1.90)]:
            p_l = [cx + (r_cb * ca - w_cb * tx) * XC, cy + (r_cb * sa - w_cb * ty)]
            p_r = [cx + (r_cb * ca + w_cb * tx) * XC, cy + (r_cb * sa + w_cb * ty)]
            parts.append(fp.sweep_openwork_bar(np.array([p_l, p_r]), half_w=0.58, height_z=z_top - 0.35, profile_kind="molded_tracery", z_bot=z_bot + 0.2, cap_round_ends=True, name="aeg4_cb"))
        # Single crisp 3-prong outer trident (`Ψ`) arching gracefully from `r = 0.67` to `r = 0.80 * r_out` cleanly inside `r_in_rim`!
        r_base = r_out * 0.66
        r_tip = r_in_rim - 0.35
        w_tr = 2.45
        p_tl = [cx + (r_tip * ca - w_tr * tx) * XC, cy + (r_tip * sa - w_tr * ty)]
        p_tc = [cx + (r_base * ca) * XC,            cy + (r_base * sa)]
        p_tr = [cx + (r_tip * ca + w_tr * tx) * XC, cy + (r_tip * sa + w_tr * ty)]
        parts.append(fp.sweep_openwork_bar(np.array([p_tl, p_tc, p_tr]), half_w=0.62, height_z=z_top - 0.20, profile_kind="molded_tracery", z_bot=z_bot + 0.2, cap_round_ends=True, name="aeg4_tr"))
    return cp.batch_add(parts)


def make_mjolnir_emblem_flat(
    cx: float,
    cy: float,
    scale: float = 1.0,
    z_bot: float = -1.40,
    z_top: float = 6.20,
) -> mf.Manifold:
    """
    Sculpted Faceted Viking *Mjölnir* (Thor's Hammer) Backlit Forge Emblem (`50°` lower chamfer, `prn=0`!):
      - Flared beveled trapezoidal hammer head with crisp central raised V-ridge
      - Sculpted banded handle rising upward to a forged suspension ring!
    """
    s = scale
    # Hammer head (`y` centered slightly below `cy` so handle rises proudly above!)
    hy = cy - 4.2 * s
    hx_w = 11.8 * s
    hy_h = 5.4 * s
    # Lower trapezoid tapers inward toward bottom (`>= 50°` print angle!)
    ring_b = np.array([
        [cx - hx_w * 0.88 * XC, hy - hy_h * 0.92, z_bot],
        [cx + hx_w * 0.88 * XC, hy - hy_h * 0.92, z_bot],
        [cx + hx_w * 1.06 * XC, hy + hy_h * 0.35, z_bot],
        [cx + hx_w * 0.72 * XC, hy + hy_h * 0.95, z_bot],
        [cx - hx_w * 0.72 * XC, hy + hy_h * 0.95, z_bot],
        [cx - hx_w * 1.06 * XC, hy + hy_h * 0.35, z_bot],
    ])
    ring_m = np.array([
        [cx - hx_w * 0.82 * XC, hy - hy_h * 0.72, z_top - 1.2],
        [cx + hx_w * 0.82 * XC, hy - hy_h * 0.72, z_top - 1.2],
        [cx + hx_w * 1.00 * XC, hy + hy_h * 0.35, z_top - 1.2],
        [cx + hx_w * 0.68 * XC, hy + hy_h * 0.88, z_top - 1.2],
        [cx - hx_w * 0.68 * XC, hy + hy_h * 0.88, z_top - 1.2],
        [cx - hx_w * 1.00 * XC, hy + hy_h * 0.35, z_top - 1.2],
    ])
    ring_t = np.array([
        [cx - hx_w * 0.62 * XC, hy - hy_h * 0.42, z_top],
        [cx + hx_w * 0.62 * XC, hy - hy_h * 0.42, z_top],
        [cx + hx_w * 0.78 * XC, hy + hy_h * 0.28, z_top],
        [cx + hx_w * 0.48 * XC, hy + hy_h * 0.62, z_top],
        [cx - hx_w * 0.48 * XC, hy + hy_h * 0.62, z_top],
        [cx - hx_w * 0.78 * XC, hy + hy_h * 0.28, z_top],
    ])
    m_head = cp.build_lofted_solid([ring_b, ring_m, ring_t], cap_ends=True, name="mjol_hd")
    # Faceted handle rising upward + forged grip bands + suspension eyelet ring!
    m_hdl = fp.sweep_openwork_bar(
        np.array([[cx, hy + 2.0 * s], [cx, cy + 12.5 * s]]),
        half_w=2.45 * s, height_z=z_top - 0.45, profile_kind="molded_tracery", z_bot=z_bot, cap_round_ends=True, name="mjol_h",
    )
    m_ring = ck.corbeled_watch_ring_flat(cx, cy + 14.5 * s, r_in=2.1 * s, r_out=4.4 * s, z_bot=z_bot, z_top=z_top - 0.3, segs=32, corbel_scale=0.50, name="mjol_r")
    # Raised inner border chevron on hammer face!
    m_chv = fp.sweep_openwork_bar(
        np.array([[cx - 6.0 * s * XC, hy + 1.5 * s], [cx, hy - 2.6 * s], [cx + 6.0 * s * XC, hy + 1.5 * s]]),
        half_w=1.05 * s, height_z=z_top + 0.85, profile_kind="molded_tracery", z_bot=z_top - 1.5, cap_round_ends=True, name="mjol_ch",
    )
    return m_head + m_hdl + m_ring + m_chv


def make_viking_shield_boss_flat(
    cx: float,
    cy: float,
    r_flange: float = 11.2,
    r_dome: float = 6.8,
    z_bot: float = -1.40,
    z_flange: float = 4.65,
    z_dome: float = 7.25,
    n_rivets: int = 6,
) -> mf.Manifold:
    """
    Authentic Viking *Umbo* (Domed Riveted Shield Boss) in flat-wrap space (`>= 50°` lower corbel!):
      - Wide beveled circular forged-iron mounting flange ringed with `n_rivets` pyramidal studs
      - Smooth hemispherical stepped boss dome (`100% grip-safe`, zero sharp points!)
    """
    parts = [
        ck.corbeled_chaton_boss_flat(cx, cy, r_base=r_flange + 0.5, r_top=r_flange, z_bot=z_bot, z_top=z_flange, jewel_dome=False, name="umbo_fl"),
        ck.corbeled_chaton_boss_flat(cx, cy, r_base=r_dome + 0.9, r_top=r_dome * 0.78, z_bot=z_flange - 0.6, z_top=z_dome - 0.85, jewel_dome=False, name="umbo_dm1"),
        sp.make_rivet_dome_flat(cx, cy, r_rivet=r_dome * 0.76, z_base=z_dome - 1.15, h_dome=1.35),
    ]
    r_rv = 0.5 * (r_flange + r_dome) + 0.35
    for k in range(n_rivets):
        a = math.radians(k * (360.0 / n_rivets) + 30.0)
        rx, ry = cx + r_rv * math.cos(a) * XC, cy + r_rv * math.sin(a)
        parts.append(sp.make_rivet_dome_flat(rx, ry, r_rivet=1.18, z_base=z_flange - 0.45, h_dome=1.05))
    return cp.batch_add(parts)


# ==============================================================================
# 7. MULTI-BODY NORSE QA GATE (DELEGATES TO PROVEN V12 HARNESS!)
# ==============================================================================
def finalize_and_qa_norse_shaft(
    m_stator_raw: mf.Manifold,
    out_stl: Path,
    title: str,
    cutter: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    m_rotors_raw: list[mf.Manifold] | None = None,
    max_grip_od: float = 66.5,
    idx: int = 1,
    engine_tag: str = "NK-1",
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
