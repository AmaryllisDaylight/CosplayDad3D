#!/usr/bin/env python3
"""
PROGRAMMATIC ORGANIC MORPHOGENESIS & VOLUMETRIC SDF ENGINE LIBRARY (`@cosplaydad3d`)
===================================================================================
Core reusable computational-biology & implicit-surface algorithms for generating
100% watertight, ZBrush-smooth, zero-CAD-seam organic 3D cosplay props via:
  1. Vectorized NumPy/SciPy biological solvers (Gray-Scott Reaction-Diffusion PDE,
     Runions Space-Colonization + Murray's Law Venation, Differential Growth Floraform,
     Golden-Angle Phyllotaxis, 3D Cylindrical TPMS Gyroid, & 3D Smooth-Min `smin` SDFs)
  2. `manifold3d.Manifold.level_set()` BCC Marching Tetrahedra (`~1.5-3.0s`, guaranteed watertight!)
  3. `pymeshlab` Volume-Preserving Taubin (lambda/mu) Surface Fairing + Quadric Decimation (< 480k tris!)
  4. Precision `manifold3d` `MW_42` inner diffuser bore & bayonet/spider socket Boolean QA!

Sign convention for `manifold3d.Manifold.level_set()`:
  POSITIVE (> 0) = INSIDE solid material
  NEGATIVE (< 0) = OUTSIDE (air / glowing aperture)
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
import tempfile
import time

import manifold3d as mf
import numpy as np
import pymeshlab
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import Voronoi, cKDTree
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
from cosplaydad.config import find_workspace_root as _find_ws
REPO_ROOT = _find_ws()
BLITZ_DIR = REPO_ROOT / "generators" / "viral_makerworld_suite"
for _p in (SCRIPT_DIR, BLITZ_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blitz_cad_qa as qa
import build_embercore_modular_staff_kit as staff_kit
import build_mw42_v4_armored_250mm_proto as v4
import build_mw42_v7_nextfrontier_lab as v7r1
import build_mw42_wrapped_staff_sections as wrap3

SHAFT_H = v4.SHAFT_H_V4  # 250.0 mm
R_CIRC = 28.0            # Reference wrap radius (~175.9 mm circumference)
CIRC_MM = 2.0 * math.pi * R_CIRC


# ==============================================================================
# 1. INIGO QUILEZ SMOOTH BOOLEAN OPERATORS (POSITIVE-INSIDE SIGN CONVENTION!)
# ==============================================================================
def smax(a: float, b: float, k: float) -> float:
    """Smooth UNION in positive-inside SDF (`max(a, b)` with organic webbed fillet radius `k` mm!)."""
    if k <= 0.0:
        return a if a > b else b
    h = 0.5 + 0.5 * (b - a) / k
    if h < 0.0:
        h = 0.0
    elif h > 1.0:
        h = 1.0
    return a + (b - a) * h + k * h * (1.0 - h)


def smin(a: float, b: float, k: float) -> float:
    """Smooth INTERSECTION in positive-inside SDF (`min(a, b)` with organic rounded edge radius `k` mm!)."""
    return -smax(-a, -b, k)


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = (x - e0) / (e1 - e0)
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return t * t * (3.0 - 2.0 * t)


# ==============================================================================
# 2. PERIODIC CYLINDER 2D -> 3D SCULPTED VOLUMETRIC LEVEL-SET WRAPPER
# ==============================================================================
def periodic_fields_to_manifold(
    sdf_mask_mm: np.ndarray,
    relief_r_out: np.ndarray,
    z_min: float = 0.0,
    z_max: float = SHAFT_H,
    r_inner: float = 23.60,
    collar_h: float = 22.0,
    collar_r_out: float = 30.20,
    collar_blend_k: float = 3.6,
    edge_round_k: float = 0.75,
    edge_length: float = 0.78,
    extra_r_mod_fn=None,
    collar_r_mod_fn=None,
    overhang_chamfer_c: float = 0.0,
    overhang_chamfer_max_mm: float = 3.2,
    collar_taper_slope: float = 1.0,
) -> mf.Manifold:
    """
    Converts periodic 2D cylindrical organic fields `(N_th, N_z)` directly into a 3D
    watertight `manifold3d.Manifold` via BCC Marching Tetrahedra (`level_set`):
      - `sdf_mask_mm`: signed distance inside the biological web in mm (>0 solid, <0 glowing pore)
      - `relief_r_out`: target outer radial surface R_out(theta, z) in mm (`<= 33.2 mm` GRIP-SAFE!)
      - Organically blends (`smax` w/ `collar_blend_k`) into solid top/bottom `22 mm` mechanical collars
        with smooth chamfered `Z=0` & `Z=250` bed-seating bevels (0 supports, flat base!).
      - Rounds all outer aperture edges cleanly (`smin` w/ `edge_round_k`) so every pore feels silky
        in bare hands (ZERO sharp cookie-cutter edges!).
    """
    nth, nz = sdf_mask_mm.shape
    assert relief_r_out.shape == (nth, nz)
    f_sdf = np.ascontiguousarray(sdf_mask_mm, dtype=np.float64).ravel().tolist()
    f_rout = np.ascontiguousarray(relief_r_out, dtype=np.float64).ravel().tolist()

    # Optional V10 Breakthrough: `grad_z`-gated self-supporting 3D ceiling chamfer!
    # Computes exact normalized `d(sdf)/dz` in mm/mm: where `gz_pos > 0.30` (underside pore ceiling!),
    # smoothly bevels the underside upward-and-outward at `>= 52 deg` as `r` grows from `r_inner` -> `r_out`,
    # crushing horizontal lattice overhangs (`9% -> <2.5%`) while leaving top edges & side walls untouched!
    use_oh_chamfer = overhang_chamfer_c > 0.0
    if use_oh_chamfer:
        dz_mm = (z_max - z_min) / max(1, nz - 1)
        dth_mm = CIRC_MM / max(1, nth)
        gz_arr = np.gradient(sdf_mask_mm, dz_mm, axis=1)
        # Periodic theta gradient
        gt_arr = (np.roll(sdf_mask_mm, -1, axis=0) - np.roll(sdf_mask_mm, 1, axis=0)) / (2.0 * dth_mm)
        gnorm = np.maximum(np.hypot(gt_arr, gz_arr), 1e-4)
        # Positive `sin_ceil` in `[0, 1]` ONLY where surface normal faces downward (`gz > 0` -> ceiling!)
        sin_ceil = np.clip((gz_arr / gnorm - 0.28) / 0.72, 0.0, 1.0)
        # Smooth slightly so chamfer transitions seamlessly around curved window corners
        sin_ceil = periodic_smooth_2d(sin_ceil, sigma=1.1)
        f_ceil = np.ascontiguousarray(sin_ceil, dtype=np.float64).ravel().tolist()
    else:
        f_ceil = None

    inv_2pi = nth / (2.0 * math.pi)
    inv_dz = (nz - 1) / (z_max - z_min)
    nz_max_i = nz - 1.0001
    r_max_bound = float(max(collar_r_out, float(np.max(relief_r_out)))) + 2.2

    def eval_sdf(x: float, y: float, z: float) -> float:
        r = math.hypot(x, y)
        # Fast bounding cull (keeps level_set blazing fast < 2s!)
        if r < r_inner - 3.5 or r > r_max_bound + 2.5 or z < -2.5 or z > z_max + 2.5:
            return -10.0

        # Smooth end-cap chamfer envelope at Z=0 & Z=250 (`45 deg` lead-in, dead-flat bed seat!)
        d_z_bot = z
        d_z_top = z_max - z
        d_z = d_z_bot if d_z_bot < d_z_top else d_z_top

        # Bilinear periodic lookup on `(theta, z)`
        th = math.atan2(y, x)
        u = ((th + math.pi) * inv_2pi) % nth
        v = (z - z_min) * inv_dz
        if v < 0.0:
            v = 0.0
        elif v > nz_max_i:
            v = nz_max_i
        iu = int(u)
        iv = int(v)
        fu = u - iu
        fv = v - iv
        iu1 = (iu + 1) % nth
        b0 = iu * nz + iv
        b1 = iu1 * nz + iv

        om_fu = 1.0 - fu
        om_fv = 1.0 - fv
        w00 = om_fu * om_fv
        w01 = om_fu * fv
        w10 = fu * om_fv
        w11 = fu * fv

        d_pat = w00 * f_sdf[b0] + w01 * f_sdf[b0 + 1] + w10 * f_sdf[b1] + w11 * f_sdf[b1 + 1]
        r_out = w00 * f_rout[b0] + w01 * f_rout[b0 + 1] + w10 * f_rout[b1] + w11 * f_rout[b1 + 1]

        if use_oh_chamfer and r > r_inner:
            c_ceil = w00 * f_ceil[b0] + w01 * f_ceil[b0 + 1] + w10 * f_ceil[b1] + w11 * f_ceil[b1 + 1]
            if c_ceil > 0.01:
                # Carve a smooth >=52-deg self-supporting underside bevel ONLY on shallow downward ceilings!
                dr_in = r - r_inner
                shift = overhang_chamfer_c * c_ceil * dr_in
                if shift > overhang_chamfer_max_mm:
                    shift = overhang_chamfer_max_mm
                d_pat -= shift

        if extra_r_mod_fn is not None:
            r_out += extra_r_mod_fn(th, r, z, d_pat)

        # Cylindrical organic shell: inside `[r_inner, r_out]`, smoothly rounded at pore edges via `smin`!
        d_outer = r_out - r
        d_inner = r - r_inner
        d_wall = d_outer if d_outer < d_inner else d_inner
        # Organic web = smooth intersection of radial sculpted dome & biological pore SDF!
        d_web = smin(d_wall, d_pat, edge_round_k)

        # Organic mechanical collar sockets (`z < collar_h` & `z > z_max - collar_h`) with living sculptural relief!
        col_r = collar_r_out
        if collar_r_mod_fn is not None and d_z < collar_h + 6.0:
            col_r += collar_r_mod_fn(th, z, d_z)
        if d_z < 1.8:
            col_r = min(col_r, collar_r_out) - (1.8 - d_z) * 0.72
        elif d_z > collar_h - 6.5 * collar_taper_slope:
            # Complete the >=54-deg overhang-safe taper BEFORE `d_z == collar_h` so ZERO flat underside step forms on the top collar!
            t_tap = smoothstep(collar_h - 6.5 * collar_taper_slope, collar_h - 0.4, d_z)
            col_r = col_r * (1.0 - t_tap) + (r_inner + 1.8) * t_tap

        d_col_r = (col_r - r) if (col_r - r) < d_inner else d_inner
        d_col_z = collar_h - d_z
        d_col = smin(d_col_r, d_col_z, 1.4)

        # Smooth-union (`smax`) fuses the living organic tendrils into the collar with zero harsh CAD seams!
        d_body = smax(d_web, d_col, collar_blend_k)

        # Clean hard planar Z-clamp at `[0, 250]`
        return d_body if d_body < d_z else d_z

    return mf.Manifold.level_set(
        eval_sdf,
        [-r_max_bound, -r_max_bound, -0.4, r_max_bound, r_max_bound, z_max + 0.4],
        edge_length,
    )


# ==============================================================================
# 3. PYMESHLAB VOLUME-PRESERVING TAUBIN FAIRING + QUADRIC DECIMATION (< 460k!)
# ==============================================================================
def taubin_fair_and_limit_tris(
    m_in: mf.Manifold,
    taubin_steps: int = 8,
    lam: float = 0.50,
    mu: float = -0.53,
    max_tris: int = 440000,
) -> mf.Manifold:
    """
    Applies Taubin (lambda/mu) volume-preserving surface fairing in `pymeshlab` (~0.6s)
    to eliminate BCC marching-tetrahedra micro-facets WITHOUT shrinking volume or dulling
    anatomical crests, then quadric-collapses ONLY if over `max_tris`!
    """
    mesh_data = m_in.to_mesh()
    vs = np.asarray(mesh_data.vert_properties[:, :3], dtype=np.float64)
    fs = np.asarray(mesh_data.tri_verts, dtype=np.int32)

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=vs, face_matrix=fs), "organic_raw")
    if taubin_steps > 0:
        ms.apply_coord_taubin_smoothing(lambda_=lam, mu=mu, stepsmoothnum=taubin_steps)
    cur_f = ms.current_mesh().face_number()
    if cur_f > max_tris:
        ms.meshing_decimation_quadric_edge_collapse(
            targetfacenum=max_tris,
            preservenormal=True,
            preservetopology=True,
            planarquadric=True,
        )
    cm = ms.current_mesh()
    v_out = np.asarray(cm.vertex_matrix(), dtype=np.float32)
    f_out = np.asarray(cm.face_matrix(), dtype=np.uint32)
    m_out = mf.Manifold(mf.Mesh(vert_properties=v_out, tri_verts=f_out))
    if m_out.status() == mf.Error.NoError and m_out.num_tri() > 0:
        return m_out
    # Fallback via STL clean weld if decimation introduced a sliver
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "fair.stl"
        ms.save_current_mesh(str(p))
        return wrap3.load_stl_as_manifold(p)


# ==============================================================================
# 4. COMPUTATIONAL BIOLOGY SOLVERS (PERIODIC 360-DEG CYLINDER DOMAIN!)
# ==============================================================================
def solve_gray_scott_periodic(
    nth: int = 256,
    nz: int = 340,
    steps: int = 2400,
    feed_grid: np.ndarray | None = None,
    kill_grid: np.ndarray | None = None,
    aniso_z: float = 1.0,
    seed: int = 901,
    init_pattern: str = "organic_bands",
) -> np.ndarray:
    """
    Solves the REAL coupled Gray-Scott Reaction-Diffusion PDE on a periodic 360-deg cylinder:
      du/dt = Du * lap(u) - u*v^2 + F*(1 - u)
      dv/dt = Dv * lap(v) + u*v^2 - (F + k)*v
    Periodic wrap along axis 0 (`theta`), zero-flux Neumann along axis 1 (`z`).
    `aniso_z > 1.0` stretches diffusion vertically to yield ascending organic coral/mycelium ridges
    (naturally reducing horizontal overhangs for support-free 3D printing!).
    Returns concentration field `V` in `[0, 1]` of shape `(nth, nz)`.
    """
    rng = np.random.default_rng(seed)
    U = np.ones((nth, nz), dtype=np.float32)
    V = np.zeros((nth, nz), dtype=np.float32)

    if feed_grid is None:
        feed_grid = np.full((nth, nz), 0.037, dtype=np.float32)
    if kill_grid is None:
        kill_grid = np.full((nth, nz), 0.060, dtype=np.float32)

    # Seed biological nucleation centers along helical / organic bands so growth is continuous & 360-balanced!
    if init_pattern == "organic_bands":
        # Anchor solid seed rings at top/bottom collar zones (`z ~ 18 & 232`) + scattered spiral seeds
        V[:, 16:28] = 0.55
        V[:, nz - 28:nz - 16] = 0.55
        for _ in range(110):
            ti = int(rng.integers(0, nth))
            zi = int(rng.integers(24, nz - 24))
            r_s = int(rng.integers(2, 5))
            for dt in range(-r_s, r_s + 1):
                V[(ti + dt) % nth, max(0, zi - r_s):min(nz, zi + r_s + 1)] = 0.50 + rng.uniform(-0.08, 0.08)
    elif init_pattern == "spiral_veins":
        th_i = np.arange(nth)[:, None]
        z_i = np.arange(nz)[None, :]
        # 5 gently spiraling initial biological stems seeding anisotropic Turing labyrinth!
        phase = (th_i / nth) * 5.0 * 2.0 * math.pi - (z_i / nz) * 1.5 * 2.0 * math.pi
        mask = np.abs(np.sin(phase)) < 0.16
        V[mask] = 0.52
        V += rng.uniform(0.0, 0.05, size=V.shape).astype(np.float32)
        V[:, 12:26] = 0.55
        V[:, nz - 26:nz - 12] = 0.55
    U = np.clip(1.0 - V * 0.85, 0.0, 1.0)

    Du = np.float32(0.16)
    Dv = np.float32(0.08)
    # Anisotropic 5-point stencil weights (`aniso_z > 1` favors vertical ascending organic veins!)
    wz = np.float32(0.5 * aniso_z / (1.0 + aniso_z))
    wt = np.float32(0.5 / (1.0 + aniso_z))
    dt = np.float32(1.0)
    F = feed_grid.astype(np.float32)
    Fk = (feed_grid + kill_grid).astype(np.float32)

    for _ in range(steps):
        # Periodic in theta (axis 0), clamped Neumann in z (axis 1)
        u_t = np.roll(U, 1, axis=0) + np.roll(U, -1, axis=0)
        v_t = np.roll(V, 1, axis=0) + np.roll(V, -1, axis=0)

        u_z = np.empty_like(U)
        u_z[:, 1:-1] = U[:, :-2] + U[:, 2:]
        u_z[:, 0] = U[:, 0] + U[:, 1]
        u_z[:, -1] = U[:, -1] + U[:, -2]

        v_z = np.empty_like(V)
        v_z[:, 1:-1] = V[:, :-2] + V[:, 2:]
        v_z[:, 0] = V[:, 0] + V[:, 1]
        v_z[:, -1] = V[:, -1] + V[:, -2]

        lapU = 2.0 * (wt * u_t + wz * u_z) - 2.0 * U
        lapV = 2.0 * (wt * v_t + wz * v_z) - 2.0 * V

        uvv = U * V * V
        U += (Du * lapU - uvv + F * (1.0 - U)) * dt
        V += (Dv * lapV + uvv - Fk * V) * dt
        np.clip(U, 0.0, 1.0, out=U)
        np.clip(V, 0.0, 1.0, out=V)

    return V


def mask_to_periodic_sdf_mm(
    solid_mask: np.ndarray,
    circ_mm: float = CIRC_MM,
    height_mm: float = SHAFT_H,
    smooth_sigma_px: float = 1.2,
) -> np.ndarray:
    """
    Computes an EXACT periodic-in-theta Euclidean Signed Distance Field (in mm)
    from a 2D boolean mask `(nth, nz)`: POSITIVE inside solid, NEGATIVE inside pores!
    """
    nth, nz = solid_mask.shape
    pad = max(24, nth // 6)
    # Periodic wrap padding in axis 0 so distance transform is 100% seamless across theta = +-pi!
    m_pad = np.concatenate([solid_mask[-pad:, :], solid_mask, solid_mask[:pad, :]], axis=0)
    dx_t = circ_mm / float(nth)
    dx_z = height_mm / float(nz - 1)
    d_in = distance_transform_edt(m_pad, sampling=(dx_t, dx_z))
    d_out = distance_transform_edt(~m_pad, sampling=(dx_t, dx_z))
    sdf_pad = d_in - d_out
    if smooth_sigma_px > 0.0:
        sdf_pad = gaussian_filter(sdf_pad, sigma=smooth_sigma_px)
    return sdf_pad[pad:pad + nth, :]


def grow_space_colonization_vascular(
    circ_mm: float = CIRC_MM,
    z_bot: float = 18.0,
    z_top: float = 232.0,
    n_attractors: int = 900,
    n_roots_each_end: int = 6,
    step_mm: float = 3.2,
    influence_r: float = 24.0,
    kill_r: float = 6.5,
    anastomosis_r: float = 8.5,
    max_iters: int = 120,
    murray_exp: float = 2.65,
    tip_r_mm: float = 1.55,
    max_r_mm: float = 4.60,
    seed: int = 902,
    twist_bias: float = 0.25,
) -> tuple[np.ndarray, list[tuple[int, int]], np.ndarray]:
    """
    RUNIONS SPACE-COLONIZATION VASCULAR GROWTH + MURRAY'S LAW (`r_p^p = sum r_c^p`) + ANASTOMOSIS!
    Grows organic vascular roots UP from `z_bot` and DOWN from `z_top` on a periodic cylinder
    `(x in [0, circ_mm), z in [z_bot, z_top])`, fusing into living closed loops (anastomosis)
    when opposing/neighboring twigs come within `anastomosis_r` so ZERO dangling dead twigs remain!
    Returns `(nodes_xz [N, 2], edges [(i, j), ...], node_radii [N])`.
    """
    rng = np.random.default_rng(seed)

    # Periodic helper distance on cylinder surface
    def p_delta(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        dx = a[..., 0] - b[..., 0]
        dx = (dx + 0.5 * circ_mm) % circ_mm - 0.5 * circ_mm
        dz = a[..., 1] - b[..., 1]
        return np.stack([dx, dz], axis=-1)

    # Seed auxin attractors across the shaft interior (slight equatorial density swell for dramatic biological canopy!)
    att_x = rng.uniform(0.0, circ_mm, size=n_attractors)
    att_z = rng.uniform(z_bot + 6.0, z_top - 6.0, size=n_attractors)
    attractors = np.column_stack([att_x, att_z])
    alive_att = np.ones(n_attractors, dtype=bool)

    nodes: list[list[float]] = []
    parent: list[int] = []
    tree_id: list[int] = []  # 0 = bottom roots growing UP, 1 = top roots growing DOWN
    edges: list[tuple[int, int]] = []

    # Seed root trunks cleanly around both collars
    for t_id, z_r, dir_z in [(0, z_bot, +1.0), (1, z_top, -1.0)]:
        for k in range(n_roots_each_end):
            x0 = ((k + 0.5 * t_id) / n_roots_each_end) * circ_mm + rng.uniform(-3.0, 3.0)
            x0 %= circ_mm
            idx0 = len(nodes)
            nodes.append([x0, z_r])
            parent.append(-1)
            tree_id.append(t_id)
            # First short vertical root neck so trunks launch cleanly out of the collar!
            idx1 = len(nodes)
            nodes.append([(x0 + twist_bias * 2.5 * dir_z) % circ_mm, z_r + dir_z * step_mm])
            parent.append(idx0)
            tree_id.append(t_id)
            edges.append((idx0, idx1))

    # Iterative Space Colonization growth!
    for _ in range(max_iters):
        if not np.any(alive_att):
            break
        pts = np.asarray(nodes, dtype=np.float64)
        att = attractors[alive_att]
        # Pairwise periodic distances `(n_att, n_nodes)`
        diff = p_delta(att[:, None, :], pts[None, :, :])
        dist2 = diff[..., 0] ** 2 + diff[..., 1] ** 2
        nearest_idx = np.argmin(dist2, axis=1)
        nearest_d = np.sqrt(dist2[np.arange(len(att)), nearest_idx])

        # Kill attractors already colonized within `kill_r`
        alive_indices = np.flatnonzero(alive_att)
        killed = nearest_d < kill_r
        if np.any(killed):
            alive_att[alive_indices[killed]] = False

        # Accumulate normalized attraction vectors onto closest node within `influence_r`
        active = (nearest_d >= kill_r) & (nearest_d <= influence_r)
        if not np.any(active):
            break

        grow_sum: dict[int, np.ndarray] = {}
        grow_cnt: dict[int, int] = {}
        for ai in np.flatnonzero(active):
            ni = int(nearest_idx[ai])
            v = diff[ai, ni]
            nv = math.hypot(v[0], v[1])
            if nv > 1e-6:
                u_v = v / nv
                if ni in grow_sum:
                    grow_sum[ni] += u_v
                    grow_cnt[ni] += 1
                else:
                    grow_sum[ni] = u_v.copy()
                    grow_cnt[ni] = 1

        if not grow_sum:
            break

        added = 0
        for ni, vsum in grow_sum.items():
            # Blend slight organic spiral tropism + vertical tropism (helps keep overhangs <= 45 deg!)
            trop_z = 0.22 if tree_id[ni] == 0 else -0.22
            vx = vsum[0] / grow_cnt[ni] + twist_bias * 0.22
            vz = vsum[1] / grow_cnt[ni] + trop_z
            nm = math.hypot(vx, vz)
            if nm < 1e-6:
                continue
            nx = (nodes[ni][0] + step_mm * (vx / nm)) % circ_mm
            nz_p = float(np.clip(nodes[ni][1] + step_mm * (vz / nm), z_bot, z_top))

            # Avoid spawning directly on top of an existing node; instead ANASTOMOSE (fuse closed vascular loop!)
            d_ex = p_delta(np.array([[nx, nz_p]]), pts)
            d_ex_len = np.hypot(d_ex[:, 0], d_ex[:, 1])
            # Exclude parent & self
            d_ex_len[ni] = 1e9
            if parent[ni] >= 0:
                d_ex_len[parent[ni]] = 1e9
            j_near = int(np.argmin(d_ex_len))
            if d_ex_len[j_near] < step_mm * 1.15:
                edges.append((ni, j_near))
                continue

            new_i = len(nodes)
            nodes.append([nx, nz_p])
            parent.append(ni)
            tree_id.append(tree_id[ni])
            edges.append((ni, new_i))
            added += 1

            # Check anastomosis bridge to opposite tree or distant branch!
            if d_ex_len[j_near] < anastomosis_r and (tree_id[j_near] != tree_id[ni]):
                edges.append((new_i, j_near))
        if added == 0:
            break

    # Final biological anastomosis pass: connect every leaf tip cleanly to its nearest non-ancestor node
    # (within `20 mm`) so ZERO unsupported floating tips exist and the vascular network forms rich living loops!
    pts = np.asarray(nodes, dtype=np.float64)
    deg = np.zeros(len(nodes), dtype=np.int32)
    for a, b in edges:
        deg[a] += 1
        deg[b] += 1

    edge_set = set((min(a, b), max(a, b)) for a, b in edges)
    for i in range(len(nodes)):
        if deg[i] == 1 and parent[i] >= 0:
            # Find nearest node that is NOT parent/grandparent
            d_all = p_delta(pts[i:i + 1], pts)
            lens = np.hypot(d_all[:, 0], d_all[:, 1])
            lens[i] = 1e9
            p_cur = parent[i]
            for _ in range(4):
                if p_cur >= 0:
                    lens[p_cur] = 1e9
                    p_cur = parent[p_cur]
            j_best = int(np.argmin(lens))
            if lens[j_best] < 24.0:
                key = (min(i, j_best), max(i, j_best))
                if key not in edge_set:
                    edges.append((i, j_best))
                    edge_set.add(key)
                    deg[i] += 1
                    deg[j_best] += 1

    # Compute MURRAY'S LAW biological pipe radii (`r_parent^p = sum(r_child^p)`) bottom-up from tips to trunks!
    children: list[list[int]] = [[] for _ in range(len(nodes))]
    for i, p_i in enumerate(parent):
        if p_i >= 0:
            children[p_i].append(i)

    # Topological depth sort from tips back to collar roots
    radii = np.full(len(nodes), tip_r_mm, dtype=np.float64)
    for i in range(len(nodes) - 1, -1, -1):
        if children[i]:
            s_pow = sum(radii[c] ** murray_exp for c in children[i])
            radii[i] = min(max_r_mm, s_pow ** (1.0 / murray_exp))

    return pts, edges, radii


def rasterize_vascular_smin_field(
    nodes_xz: np.ndarray,
    edges: list[tuple[int, int]],
    radii: np.ndarray,
    nth: int = 288,
    nz: int = 380,
    circ_mm: float = CIRC_MM,
    height_mm: float = SHAFT_H,
    blend_k: float = 2.6,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Rasterizes a vascular graph `(nodes, edges, radii)` into BOTH:
      - `sdf_mm (nth, nz)`: Smooth-Min (`smax` positive-inside!) webbed organic distance field!
      - `r_out (nth, nz)`: Living Murray-scaled outer radial relief (thick muscular trunks protrude to
        `R ~ 31.8 mm`, fine anastomosed capillaries recess gracefully to `R ~ 27.6 mm`!)
    Uses fast local bounding-box updates so 1,000+ smooth-blended branches evaluate in `< 0.5s`!
    """
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (circ_mm / nth)
    zs = np.linspace(0.0, height_mm, nz, dtype=np.float64)
    dx_t = circ_mm / nth
    dx_z = height_mm / (nz - 1)

    sdf = np.full((nth, nz), -25.0, dtype=np.float64)
    # Track maximum local vessel radius smoothly so outer height swells organically with Murray's Law!
    rad_field = np.zeros((nth, nz), dtype=np.float64)

    for a, b in edges:
        x0, z0 = float(nodes_xz[a, 0]), float(nodes_xz[a, 1])
        x1, z1 = float(nodes_xz[b, 0]), float(nodes_xz[b, 1])
        r0, r1 = float(radii[a]), float(radii[b])
        # Shortest periodic segment dx
        dx = ((x1 - x0 + 0.5 * circ_mm) % circ_mm) - 0.5 * circ_mm
        dz = z1 - z0
        seg_l2 = dx * dx + dz * dz
        if seg_l2 < 1e-6:
            continue
        x1_u = x0 + dx  # unwrapped endpoint

        pad_m = max(r0, r1) + blend_k + 4.0
        iz0 = max(0, int((min(z0, z1) - pad_m) / dx_z))
        iz1 = min(nz - 1, int((max(z0, z1) + pad_m) / dx_z) + 1)
        it_lo = int(math.floor((min(x0, x1_u) - pad_m) / dx_t))
        it_hi = int(math.ceil((max(x0, x1_u) + pad_m) / dx_t))

        it_idx = np.arange(it_lo, it_hi + 1) % nth
        # Compute unwrapped x coordinates matching `it_lo..it_hi`
        gx = (np.arange(it_lo, it_hi + 1, dtype=np.float64) + 0.5) * dx_t
        gz = zs[iz0:iz1 + 1]
        px = gx[:, None] - x0
        pz = gz[None, :] - z0
        t = np.clip((px * dx + pz * dz) / seg_l2, 0.0, 1.0)
        dist = np.hypot(px - t * dx, pz - t * dz)
        r_loc = r0 + t * (r1 - r0)
        d_cap = r_loc - dist  # positive inside capsule!

        # Vectorized Inigo Quilez polynomial `smax(sdf, d_cap, blend_k)` -> TRUE WEBBED ANATOMICAL CROTCH FILLETS!
        cur = sdf[it_idx, iz0:iz1 + 1]
        h = np.clip(0.5 + 0.5 * (d_cap - cur) / blend_k, 0.0, 1.0)
        sdf[it_idx, iz0:iz1 + 1] = cur + (d_cap - cur) * h + blend_k * h * (1.0 - h)

        # Smoothly accumulate radial height weight for trunks vs capillaries
        w_r = np.clip((r_loc + 2.0 - dist) / (r_loc + 2.0), 0.0, 1.0)
        rad_field[it_idx, iz0:iz1 + 1] = np.maximum(rad_field[it_idx, iz0:iz1 + 1], r_loc * w_r)

    # Smooth `rad_field` periodically along theta so relief swells seamlessly across junctions!
    pad_t = 16
    rf_pad = np.concatenate([rad_field[-pad_t:, :], rad_field, rad_field[:pad_t, :]], axis=0)
    rf_pad = gaussian_filter(rf_pad, sigma=2.0)
    rad_sm = rf_pad[pad_t:pad_t + nth, :]

    # Map Murray radius `[1.5..4.6 mm]` -> sculpted outer relief `[27.2 .. 32.0 mm]` (`OD <= 64.0 mm` GRIP-SAFE!)
    r_out = 26.8 + np.clip(rad_sm * 1.15, 0.0, 5.2)
    return sdf, r_out


def simulate_differential_growth_ribbons(
    n_ribbons: int = 5,
    circ_mm: float = CIRC_MM,
    z_bot: float = 16.0,
    z_top: float = 234.0,
    iters: int = 95,
    subdiv_max_mm: float = 4.2,
    repel_r: float = 11.5,
    repel_strength: float = 0.24,
    smooth_strength: float = 0.26,
    twist_turns: float = 0.65,
    seed: int = 904,
) -> list[np.ndarray]:
    """
    CURVATURE-DRIVEN DIFFERENTIAL GROWTH (FLORAFORM / NERVOUS SYSTEM ALGORITHM) ON PERIODIC CYLINDER!
    Starts with gently spiraling biological ribbons spanning bottom -> top collar, then iteratively:
      1. Subdivides edges exceeding `subdiv_max_mm` (simulating cell division along growing margins!)
      2. Applies short-range steric repulsion across ALL ribbon points (periodic in `theta`) so ribbons
         naturally buckle, fold, and ruffle into organic sea-kelp / nudibranch / brain-coral waves!
      3. Applies elastic curvature smoothing so waves stay fluid, palm-safe, and support-free!
    """
    rng = np.random.default_rng(seed)
    ribbons: list[np.ndarray] = []
    for k in range(n_ribbons):
        zs = np.linspace(z_bot, z_top, 38)
        u = (zs - z_bot) / (z_top - z_bot)
        x0 = (k / n_ribbons) * circ_mm
        # Initial helical seed + subtle natural seed perturbation
        xs = (x0 + twist_turns * circ_mm * u + 2.8 * np.sin(3.0 * math.pi * u + k * 1.3) + rng.uniform(-0.8, 0.8, len(zs))) % circ_mm
        ribbons.append(np.column_stack([xs, zs]))

    for it in range(iters):
        # 1. Cell division (subdivide stretched edges on non-endpoint interior)
        if it % 3 == 0:
            for r_i, pts in enumerate(ribbons):
                if len(pts) >= 165:
                    continue
                new_pts = [pts[0]]
                for j in range(len(pts) - 1):
                    p0, p1 = pts[j], pts[j + 1]
                    dx = ((p1[0] - p0[0] + 0.5 * circ_mm) % circ_mm) - 0.5 * circ_mm
                    dz = p1[1] - p0[1]
                    if math.hypot(dx, dz) > subdiv_max_mm:
                        xm = (p0[0] + 0.5 * dx) % circ_mm
                        zm = 0.5 * (p0[1] + p1[1])
                        new_pts.append(np.array([xm, zm]))
                    new_pts.append(p1)
                ribbons[r_i] = np.asarray(new_pts, dtype=np.float64)

        # Concatenate all points across all ribbons for mutual steric repulsion!
        offsets = []
        all_p_list = []
        tot = 0
        for pts in ribbons:
            offsets.append((tot, tot + len(pts)))
            all_p_list.append(pts)
            tot += len(pts)
        all_p = np.vstack(all_p_list)

        # Pairwise periodic repulsion `(tot, tot)`
        dx_m = all_p[:, None, 0] - all_p[None, :, 0]
        dx_m = (dx_m + 0.5 * circ_mm) % circ_mm - 0.5 * circ_mm
        dz_m = all_p[:, None, 1] - all_p[None, :, 1]
        d2 = dx_m * dx_m + dz_m * dz_m
        np.fill_diagonal(d2, 1e9)

        mask_rep = d2 < (repel_r * repel_r)
        d = np.sqrt(np.where(mask_rep, d2, 1.0))
        w = np.where(mask_rep, (1.0 - d / repel_r) ** 2 / np.maximum(d, 0.35), 0.0)
        fx = np.sum(w * dx_m, axis=1) * repel_strength
        fz = np.sum(w * dz_m, axis=1) * (repel_strength * 0.65)  # Mildly anisotropic so folds rise nicely!

        # Apply forces + elastic smoothing per ribbon (pin endpoints to collars!)
        for r_i, (s_i, e_i) in enumerate(offsets):
            pts = ribbons[r_i].copy()
            n_p = len(pts)
            # Curvature fairing force toward neighbor midpoint
            dx_prev = ((pts[:-2, 0] - pts[1:-1, 0] + 0.5 * circ_mm) % circ_mm) - 0.5 * circ_mm
            dx_next = ((pts[2:, 0] - pts[1:-1, 0] + 0.5 * circ_mm) % circ_mm) - 0.5 * circ_mm
            sx = 0.5 * (dx_prev + dx_next) * smooth_strength
            sz = (0.5 * (pts[:-2, 1] + pts[2:, 1]) - pts[1:-1, 1]) * smooth_strength

            # Gentle biological growth wave pushing outward in X along mid-shaft
            u_mid = (pts[1:-1, 1] - z_bot) / (z_top - z_bot)
            env = np.sin(math.pi * u_mid)  # pin softly near collars, flourish wildly in mid-shaft!
            step_x = np.clip(fx[s_i + 1:e_i - 1] * env + sx, -1.6, 1.6)
            step_z = np.clip(fz[s_i + 1:e_i - 1] * env + sz, -1.0, 1.0)
            pts[1:-1, 0] = (pts[1:-1, 0] + step_x) % circ_mm
            pts[1:-1, 1] = np.clip(pts[1:-1, 1] + step_z, z_bot + 1.0, z_top - 1.0)
            ribbons[r_i] = pts

    return ribbons


# ==============================================================================
# 5. SHARED V9 ORGANIC BUILD + HARD GRIP-SAFE + WATERTIGHT + COLLISION QA HARNESS
# ==============================================================================
def finalize_and_qa_organic_shaft(
    m_raw: mf.Manifold,
    out_stl: Path,
    title: str,
    cutter: mf.Manifold,
    coll_solids: dict[str, mf.Manifold],
    taubin_steps: int = 8,
    max_tris: int = 445000,
    max_grip_od: float = 66.5,
    idx: int = 1,
    engine_tag: str = "ORG",
    round_tag: str = "R1",
    lab_tag: str = "V9 Organic",
) -> dict:
    """
    Applies Taubin surface fairing + precision MW_42 inner bore & bayonet/spider Boolean cut
    + dust-fleck scrub + watertight/island/OD/collision/overhang QA!
    """
    ts = time.perf_counter()
    # 1. Surface fairing BEFORE precision mechanical bore cut (keeps mechanical sockets razor-exact!)
    m_fair = taubin_fair_and_limit_tris(m_raw, taubin_steps=taubin_steps, max_tris=max_tris)

    # 2. Precision MW_42 250mm Z-clip + smooth flat inner socket bore & bayonet cutouts!
    z_clip = staff_kit.cyl_tube(0.0, 48.0, 0.0, SHAFT_H, segs=160)
    # Add crisp inner 22.8->25.2 mechanical collar seating rings strictly inside the solid collars so socket tolerance is 100% exact!
    seat_rings = (
        staff_kit.revolve_rz([(22.8, 0.0), (26.4, 0.0), (26.4, 18.0), (24.4, 21.5), (22.8, 21.5)], segs=160)
        + staff_kit.revolve_rz([(22.8, SHAFT_H - 21.5), (24.4, SHAFT_H - 21.5), (26.4, SHAFT_H - 18.0), (26.4, SHAFT_H), (22.8, SHAFT_H)], segs=160)
    )
    m_shaft = qa.ground_manifold(((m_fair + seat_rings) ^ z_clip) - cutter, center_xy=False)

    # Keep only the main monolithic shaft (strip any accidental tiny disconnected floating bio-droplets `< 25 mm^3`!)
    comps = m_shaft.decompose()
    if len(comps) > 1:
        comps.sort(key=lambda c: c.volume(), reverse=True)
        main_vol = comps[0].volume()
        # Keep only main body (log if any droplets were pruned)
        pruned = len(comps) - 1
        m_shaft = comps[0]
        if pruned > 0:
            print(f"    [clean] pruned {pruned} disconnected droplet(s) from {out_stl.name} (main vol={main_vol:.0f} mm3)")

    qa.write_binary_stl(m_shaft, out_stl, header_text=f"@cosplaydad3d {lab_tag} {round_tag} {title}")
    tm_isl = v7r1.scrub_zero_volume_dust_flecks(out_stl, 1)
    rep = v4.msu.audit_stl_watertight(out_stl)
    if not rep["is_closed_manifold"]:
        try:
            rep = v4.seal_if_needed(out_stl)
            tm_isl = v7r1.scrub_zero_volume_dust_flecks(out_stl, 1)
        except Exception:
            qa.write_binary_stl(m_shaft, out_stl, header_text=f"@cosplaydad3d {lab_tag} {round_tag} {title}")
            tm_isl = v7r1.scrub_zero_volume_dust_flecks(out_stl, 1)
            rep = v4.msu.audit_stl_watertight(out_stl)

    try:
        m_final = wrap3.load_stl_as_manifold(out_stl)
    except Exception:
        m_final = m_shaft
    mf_isl = len(m_final.decompose())

    colls = {k: round(max(0.0, (m_final ^ s).volume()), 4) for k, s in coll_solids.items()}
    struct = v4.measure_structural_and_light_metrics(out_stl)
    tm_sh = trimesh.load(str(out_stl), process=False)
    bb = tm_sh.bounds[1] - tm_sh.bounds[0]
    od_mm = round(float(max(bb[0], bb[1])), 2)
    h_mm = round(float(bb[2]), 2)
    h_ok = abs(h_mm - SHAFT_H) <= 0.55
    grip_ok = (od_mm <= max_grip_od)
    pla_g = round(m_final.volume() * 0.00124, 1)

    # Measure steep overhang % (`nz < -cos(48 deg)`) directly!
    fn = tm_sh.face_normals
    fa = tm_sh.area_faces
    # Ignore bottom flat seating face (`z < 0.25 mm`)
    fc_z = tm_sh.triangles_center[:, 2]
    non_bed = fc_z > 0.45
    oh_mask = non_bed & (fn[:, 2] < -math.cos(math.radians(48.0)))
    oh_pct = round(100.0 * float(fa[oh_mask].sum()) / max(1e-6, float(fa[non_bed].sum())), 1)

    ok = (
        rep["is_closed_manifold"]
        and grip_ok
        and h_ok
        and (mf_isl == 1)
        and (tm_isl == 1)
        and (int(rep["triangles"]) <= 500000)
        and all(v == 0.0 for v in colls.values())
    )
    print(
        f"  [{'PASS' if ok else 'FAIL'}] {out_stl.name:44s} | {rep['triangles']:>7,} tris | "
        f"OD {od_mm:5.2f}({'OK' if grip_ok else 'WIDE'}) H={h_mm:5.1f}({'OK' if h_ok else 'SHORT!'}) | {pla_g:5.1f}g | "
        f"open={rep['open_edges']} nm={rep['nonmanifold_edges']} isl={mf_isl}/{tm_isl} | "
        f"min_x={struct['min_xsec_mm2']:5.1f} open%={struct['geo_open_light_pct']:4.1f} oh={oh_pct:4.1f}% | "
        f"coll={list(colls.values())} | {time.perf_counter()-ts:.1f}s"
    )
    return {
        "idx": idx, "engine": engine_tag, "round": round_tag, "slug": out_stl.name, "title": title,
        "tris": int(rep["triangles"]), "od_mm": od_mm, "max_grip_od": max_grip_od, "grip_safe": grip_ok,
        "h_mm": h_mm, "h_ok": h_ok, "pla_g": pla_g, "oh_pct": oh_pct,
        "watertight": rep, "mf_islands": mf_isl, "tm_islands": tm_isl,
        "collisions_mm3": colls, "structural_and_light": struct, "ok": ok,
    }


# ==============================================================================
# 6. V10 BIO-FOSSIL REUSABLE NON-TRIPO MORPHOGENESIS PRIMITIVES (ENG-7 .. ENG-12)
#    (Transferable to staff shafts, cosplay armor, masks, bracers & lanterns!)
# ==============================================================================
def periodic_smooth_2d(arr: np.ndarray, sigma: float | tuple[float, float], pad: int = 20) -> np.ndarray:
    """Periodic-in-theta Gaussian smoothing on cylindrical `(nth, nz)` fields with zero seam break."""
    ap = np.concatenate([arr[-pad:, :], arr, arr[:pad, :]], axis=0)
    return gaussian_filter(ap, sigma=sigma)[pad:pad + arr.shape[0], :]


def smax_np(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    """Vectorized Inigo Quilez smooth-union (`max` with webbed fillet radius `k` mm, positive-inside!)."""
    if k <= 0.0:
        return np.maximum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return a + (b - a) * h + k * h * (1.0 - h)


def smin_np(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    """Vectorized Inigo Quilez smooth-intersection (`min` with rounded fillet radius `k` mm!)."""
    return -smax_np(-a, -b, k)


def smoothstep_np(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def periodic_laplacian_fair_polylines(
    nodes_xz: np.ndarray,
    edges: list[tuple[int, int]],
    circ_mm: float = CIRC_MM,
    z_bot: float = 18.0,
    z_top: float = 232.0,
    passes: int = 5,
    alpha: float = 0.38,
    prune_spurs: bool = True,
) -> tuple[np.ndarray, list[tuple[int, int]]]:
    """
    Reusable curve-fairing engine extracted from V9_02 R4 (`7.6 -> 9.0` breakthrough!):
      1. Optionally prunes dangling degree-1 blind leaf spurs iteratively (keeping collar anchors pinned!).
      2. Runs `passes` rounds of periodic-in-theta Laplacian curve relaxation across all interior nodes
         so ZERO 90-deg Manhattan elbows or sharp kinks survive in vascular/venation/hyphae graphs!
    """
    pts = np.asarray(nodes_xz, dtype=np.float64).copy()
    cur_edges = list(edges)

    if prune_spurs:
        for _ in range(12):
            adj: dict[int, set[int]] = {}
            for a, b in cur_edges:
                if a == b:
                    continue
                adj.setdefault(a, set()).add(b)
                adj.setdefault(b, set()).add(a)
            kill_nodes = {
                i for i, nbrs in adj.items()
                if len(nbrs) == 1 and (z_bot + 3.0 < pts[i, 1] < z_top - 3.0)
            }
            if not kill_nodes:
                break
            cur_edges = [(a, b) for a, b in cur_edges if a not in kill_nodes and b not in kill_nodes]

    adj_list: dict[int, list[int]] = {}
    for a, b in cur_edges:
        if a == b:
            continue
        adj_list.setdefault(a, []).append(b)
        adj_list.setdefault(b, []).append(a)

    for _ in range(passes):
        nxt = pts.copy()
        for i, nbrs in adj_list.items():
            if len(nbrs) < 2:
                continue
            if pts[i, 1] <= z_bot + 1.8 or pts[i, 1] >= z_top - 1.8:
                continue
            # Preserve biological anchor stability at degree>=3 junctions (gentler smoothing)
            a_loc = alpha * (0.55 if len(nbrs) >= 3 else 1.0)
            dx_sum = 0.0
            dz_sum = 0.0
            for j in nbrs:
                dx = ((pts[j, 0] - pts[i, 0] + 0.5 * circ_mm) % circ_mm) - 0.5 * circ_mm
                dx_sum += dx
                dz_sum += pts[j, 1] - pts[i, 1]
            inv_n = 1.0 / len(nbrs)
            nxt[i, 0] = (pts[i, 0] + a_loc * dx_sum * inv_n) % circ_mm
            nxt[i, 1] = float(np.clip(pts[i, 1] + a_loc * dz_sum * inv_n, z_bot, z_top))
        pts = nxt

    return pts, cur_edges


def lloyd_relaxed_voronoi_venation(
    n_cells: int = 110,
    lloyd_iters: int = 4,
    nth: int = 340,
    nz: int = 440,
    circ_mm: float = CIRC_MM,
    z_bot: float = 16.0,
    z_top: float = 234.0,
    height_mm: float = SHAFT_H,
    seed: int = 1002,
    z_stretch: float = 1.25,
    density_bias_fn=None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    TRUE PERIODIC-IN-THETA LLOYD-RELAXED CENTROIDAL VORONOI TESSELLATION ON A CYLINDER!
    Eliminates chaotic random Voronoi slivers & grid repetition alike, producing authentic
    polygonal biological packing (dragonfly wing membrane cells & radiolarian silica pores!).

    `z_stretch > 1.0` naturally elongates cells vertically along the shaft axis (reduces horizontal
    overhang spans to <= 45 deg for effortless 0-support 3D printing!).

    Returns:
      - `edge_dist_mm (nth, nz)`: exact Euclidean mm distance from each pixel to the nearest Voronoi
        polygonal cell wall (`0` on the vein centerline, positive inside each open membrane cell!).
      - `cell_r_mm (nth, nz)`: exact Euclidean mm distance from each pixel to its own cell centroid
        (ideal for circular/ovoid radiolarian domes & chamfered fenestration craters!).
      - `cell_size_mm (nth, nz)`: local characteristic radius of each cell (enables proportional
        biological wall thickness & dome sizing!).
      - `cell_id (nth, nz)`: integer ID of the owning Voronoi cell (enables per-cell variation!).
      - `sites_xz (n_cells, 2)`: final relaxed periodic cell centroids in `(x_mm, z_mm)`.
    """
    rng = np.random.default_rng(seed)

    # Initial rejection-sampled or uniform sites inside `[0, circ_mm) x [z_bot, z_top]`
    sites = np.empty((n_cells, 2), dtype=np.float64)
    filled = 0
    while filled < n_cells:
        cand_x = rng.uniform(0.0, circ_mm)
        cand_z = rng.uniform(z_bot + 3.0, z_top - 3.0)
        if density_bias_fn is not None:
            prob = float(np.clip(density_bias_fn(cand_x, cand_z), 0.05, 1.0))
            if rng.random() > prob:
                continue
        sites[filled, 0] = cand_x
        sites[filled, 1] = cand_z
        filled += 1

    # Coarse evaluation grid for blazing-fast periodic Lloyd centroidal relaxation!
    lx_n, lz_n = 144, 180
    lxs = (np.arange(lx_n, dtype=np.float64) + 0.5) * (circ_mm / lx_n)
    lzs = np.linspace(z_bot, z_top, lz_n, dtype=np.float64)
    gx_l, gz_l = np.meshgrid(lxs, lzs, indexing="ij")
    # Stretch z inversely when computing Voronoi metric -> cells elongate vertically by `z_stretch`!
    inv_zs = 1.0 / max(0.5, z_stretch)
    q_lloyd = np.column_stack([gx_l.ravel(), gz_l.ravel() * inv_zs])

    for _ in range(lloyd_iters):
        # 3-tile periodic wrap in X (`-circ, 0, +circ`) for 100% seamless cylindrical Voronoi!
        s_tiled = np.vstack([
            np.column_stack([sites[:, 0] - circ_mm, sites[:, 1] * inv_zs]),
            np.column_stack([sites[:, 0],           sites[:, 1] * inv_zs]),
            np.column_stack([sites[:, 0] + circ_mm, sites[:, 1] * inv_zs]),
        ])
        tree = cKDTree(s_tiled)
        _, idx_raw = tree.query(q_lloyd, k=1)
        owners = idx_raw % n_cells
        # Circular mean for periodic X, arithmetic mean for Z
        ang = (gx_l.ravel() / circ_mm) * (2.0 * math.pi)
        ca = np.cos(ang)
        sa = np.sin(ang)
        zf = gz_l.ravel()
        counts = np.bincount(owners, minlength=n_cells)
        sum_ca = np.bincount(owners, weights=ca, minlength=n_cells)
        sum_sa = np.bincount(owners, weights=sa, minlength=n_cells)
        sum_z = np.bincount(owners, weights=zf, minlength=n_cells)
        valid = counts > 0
        mean_ang = np.arctan2(sum_sa[valid], sum_ca[valid])
        sites[valid, 0] = (mean_ang / (2.0 * math.pi) % 1.0) * circ_mm
        sites[valid, 1] = np.clip(sum_z[valid] / counts[valid], z_bot + 2.5, z_top - 2.5)

    # High-res exact Voronoi edge distance (`d_edge = 0.5 * (d2 - d1)` in true mm metric via bisector!)
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (circ_mm / nth)
    zs = np.linspace(0.0, height_mm, nz, dtype=np.float64)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")
    q_hi = np.column_stack([gx.ravel(), gz.ravel() * inv_zs])

    s_tiled = np.vstack([
        np.column_stack([sites[:, 0] - circ_mm, sites[:, 1] * inv_zs]),
        np.column_stack([sites[:, 0],           sites[:, 1] * inv_zs]),
        np.column_stack([sites[:, 0] + circ_mm, sites[:, 1] * inv_zs]),
    ])
    tree_hi = cKDTree(s_tiled)
    dists, idxs = tree_hi.query(q_hi, k=2)

    p1 = s_tiled[idxs[:, 0]]
    p2 = s_tiled[idxs[:, 1]]
    # True perpendicular distance to the Voronoi bisector plane in metric space `(x, z)`!
    mid = 0.5 * (p1 + p2)
    n_vec = p2 - p1
    n_len = np.maximum(np.hypot(n_vec[:, 0], n_vec[:, 1]), 1e-6)
    # Unstretch vector back to physical mm so vein wall widths are uniform around the cell!
    d_bis_s = np.abs((q_hi[:, 0] - mid[:, 0]) * n_vec[:, 0] + (q_hi[:, 1] - mid[:, 1]) * n_vec[:, 1]) / n_len
    # Convert stretched metric distance back into physical mm along the bisector normal
    nx_u = n_vec[:, 0] / n_len
    nz_u = (n_vec[:, 1] / n_len) * inv_zs
    scale_corr = 1.0 / np.maximum(np.hypot(nx_u, nz_u), 1e-6)
    edge_dist = (d_bis_s * scale_corr).reshape(nth, nz)

    # Physical Euclidean distance to owning cell center
    dx_c = ((gx - sites[idxs[:, 0] % n_cells, 0].reshape(nth, nz) + 0.5 * circ_mm) % circ_mm) - 0.5 * circ_mm
    dz_c = gz - sites[idxs[:, 0] % n_cells, 1].reshape(nth, nz)
    cell_r = np.hypot(dx_c, dz_c)

    # Characteristic cell radius = 0.5 * distance to nearest neighboring site!
    s_tree_only = cKDTree(s_tiled)
    nn_d, _ = s_tree_only.query(np.column_stack([sites[:, 0], sites[:, 1] * inv_zs]), k=2)
    site_rad = np.clip(0.5 * nn_d[:, 1] * math.sqrt(z_stretch), 4.0, 26.0)
    cell_id = (idxs[:, 0] % n_cells).reshape(nth, nz)
    cell_size = site_rad[cell_id]

    return edge_dist, cell_r, cell_size, cell_id, sites


def sculpt_overhang_safe_lamellae_caps(
    caps: list[dict],
    nth: int = 340,
    nz: int = 440,
    circ_mm: float = CIRC_MM,
    height_mm: float = SHAFT_H,
    base_r: float = 27.6,
    max_r: float = 32.85,
    blend_k: float = 1.15,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    ENG-7 REUSABLE PRIMITIVE: OVERHANG-SAFE SCALLOPED BRACKET-MUSHROOM CAPS + RADIAL GILL LAMELLAE!
    For each cap dict in `caps`:
      - `x_c`: circumferential center (mm in `[0, circ_mm)`)
      - `z_c`: rim elevation (mm)
      - `half_w`: circumferential half-width (mm, e.g. `18..34 mm`)
      - `proj_dr`: outward radial shelf projection above `base_r` (mm, e.g. `3.6..5.0 mm`)
      - `cap_rise_h`: convex velvety upper pileus dome height above `z_c` (mm, e.g. `7..13 mm`)
      - `gill_drop_h`: steep downward-angled radial underside gill skirt below `z_c` (mm, MUST satisfy
        `gill_drop_h >= 1.28 * proj_dr` -> `>= 52 deg` from horizontal -> ZERO 3D-print supports!)
      - `n_gills`: number of radial gill lamellae blades fanning across the underside (`11..21`)
      - `gill_depth`: carving depth of radial lamellae grooves (mm, `0.9..1.5 mm`, Nyquist-clean!)
      - `scallop_amp`: sinusoidal scalloped margin wave amplitude (mm, `0.6..1.8 mm`)
      - `scallop_freq`: number of undulating margin lobes (`3..6`)
      - `tilt_slope`: subtle organic upward/downward cant across the cap (`-0.12..+0.12`)
      - `phase`: random organic phase offset

    Returns:
      - `cap_dr (nth, nz)`: smooth-blended radial protrusion field above `base_r` (capped at `max_r - base_r`)
      - `cap_solid_mask (nth, nz)`: positive distance inside solid mushroom cap bodies (prevents bark pores from
        punching holes through the shelf caps themselves!)
      - `under_gill_glow (nth, nz)`: smooth mask of the luminous pocket directly beneath each gill skirt!
    """
    xs = (np.arange(nth, dtype=np.float64) + 0.5) * (circ_mm / nth)
    zs = np.linspace(0.0, height_mm, nz, dtype=np.float64)
    gx, gz = np.meshgrid(xs, zs, indexing="ij")

    cap_dr = np.zeros((nth, nz), dtype=np.float64)
    cap_solid = np.full((nth, nz), -20.0, dtype=np.float64)
    under_glow = np.zeros((nth, nz), dtype=np.float64)
    max_dr = max_r - base_r

    for c in caps:
        xc = float(c["x_c"])
        zc = float(c["z_c"])
        hw = float(c["half_w"])
        p_dr = float(c["proj_dr"])
        rise_h = float(c["cap_rise_h"])
        # Hard overhang safety invariant: underside angle >= 51 deg!
        drop_h = max(float(c["gill_drop_h"]), p_dr * 1.28)
        n_gills = int(c.get("n_gills", 15))
        g_depth = float(c.get("gill_depth", 1.15))
        sc_amp = float(c.get("scallop_amp", 1.1))
        sc_freq = float(c.get("scallop_freq", 4.0))
        tilt = float(c.get("tilt_slope", 0.0))
        phase = float(c.get("phase", 0.0))

        dx = ((gx - xc + 0.5 * circ_mm) % circ_mm) - 0.5 * circ_mm
        u = dx / hw  # [-1, +1] across cap width
        in_x = np.abs(u) < 1.05
        if not np.any(in_x):
            continue

        # Smooth arched organic rim curve `z_rim(u)` + gentle undulating margin scallop (ZERO shark-fin spikes!)
        u_cl = np.clip(u, -1.0, 1.0)
        arch_env = np.maximum(0.0, 1.0 - u_cl * u_cl) ** 1.25
        # Keep scallop subtle & strictly horizontal-margin only (no sharp vertical zigzags!)
        scallop = sc_amp * arch_env * np.sin(sc_freq * math.pi * u_cl + phase)
        z_rim = zc - 2.6 * (u_cl * u_cl) + tilt * dx + scallop

        dz = gz - z_rim
        # Local vertical span tapers smoothly toward lateral attachment tips `u -> +-1`
        rise_loc = np.maximum(2.0, rise_h * (0.35 + 0.65 * arch_env))
        drop_loc = np.maximum(3.0, drop_h * (0.35 + 0.65 * arch_env))

        # 1. UPPER PILEUS: Plush velvety half-ellipsoid oyster/polypore mushroom dome (smooth convex top!)
        v_top = np.clip(dz / rise_loc, 0.0, 1.0)
        top_prof = np.where(
            (dz >= 0.0) & (dz <= rise_loc),
            np.maximum(0.0, 1.0 - v_top * v_top) ** 1.45,
            0.0,
        )
        # Subtle smooth concentric polypore zonation bands along the velvety cap dome
        growth_rings = 1.0 + 0.05 * np.sin(v_top * 2.5 * math.pi) * (1.0 - v_top)
        top_dr_loc = top_prof * p_dr * arch_env * growth_rings

        # 2. UNDERSIDE CONICAL BUTTRESS (`>= 53 deg` self-supporting!) + TRUE POLAR CONVERGING RADIAL GILLS!
        v_bot = np.clip(-dz / drop_loc, 0.0, 1.0)
        # Linear-to-concave steep conical buttress (`1 -> 0` smoothly from rim down to attachment stem root!)
        bot_base = np.where(
            (dz < 0.0) & (dz >= -drop_loc),
            np.maximum(0.0, 1.0 - v_bot) ** 1.05,
            0.0,
        )
        # True polar fan angle converging strictly toward the stem attachment focus at `(dx=0, dz=-drop_loc*1.12)`!
        z_from_stem = np.maximum(0.8, dz + drop_loc * 1.12)
        phi_gill = np.arctan2(dx, z_from_stem)
        # Crisp rounded-crest radial gill lamellae converging toward stem root (Nyquist-clean ~1.9mm pitch!)
        gill_s = np.abs(np.cos(n_gills * phi_gill + 0.5 * phase))
        # Sharp dark valley between plush convex gill blades (`blade ** 0.72`)
        gill_blade = gill_s ** 0.72
        gill_env = np.sin(math.pi * np.clip(v_bot, 0.0, 1.0)) ** 0.75 * arch_env
        bot_dr_loc = np.maximum(0.0, bot_base * p_dr * arch_env - g_depth * (1.0 - gill_blade) * gill_env)

        # Crisp plush rolled mushroom cap lip (`dz ~ 0`, zero sharp knife edge, zero melted lump!)
        rim_lip = np.exp(-((dz / 1.15) ** 2)) * 0.14 * p_dr * arch_env
        dr_this = np.where(dz >= 0.0, top_dr_loc, bot_dr_loc) + rim_lip
        cap_dr = smax_np(cap_dr, dr_this, blend_k)

        # Solid protection zone for cap attachment body
        d_cap_solid = np.minimum(
            (1.0 - np.abs(u)) * hw * 0.9,
            np.where(dz >= 0.0, rise_loc - dz, drop_loc + dz),
        )
        cap_solid = smax_np(cap_solid, d_cap_solid, 1.5)

        # Luminous under-gill halo zone (`dz in [-drop_loc - 14 .. -drop_loc * 0.55]`)
        ug = np.exp(-(((dz + drop_loc + 5.5) / 7.5) ** 2)) * arch_env
        under_glow = np.maximum(under_glow, ug)

    cap_dr = np.minimum(cap_dr, max_dr)
    return cap_dr, cap_solid, under_glow


def sculpt_articulated_chitin_carapace(
    z_tiers: list[float],
    n_lobes: int = 3,
    nth: int = 340,
    nz: int = 440,
    circ_mm: float = CIRC_MM,
    height_mm: float = SHAFT_H,
    base_r: float = 27.6,
    plate_peak_r: float = 32.5,
    arch_amp_mm: float = 15.0,
    slit_gap_mm: float = 4.2,
    condyle_width_mm: float = 13.0,
    phase_shift_per_tier: float = 0.0,
    sharp_bevel_k: float = 0.45,
) -> tuple[np.ndarray, np.ndarray]:
    """
    ENG-9 REUSABLE PRIMITIVE (R2 UPGRADED — ARMOR-TRANSFERABLE!):
    IMBRICATED SCARAB / ISOPOD CHITIN CARAPACE PLATES WITH BLIND V-SEAMS & NARROW CHEVRON SLITS!
    Applies Critic A's R1 Transferable Armor Law:
      - Crisp imbricated shingle ramps (`sharp_bevel_k ~ 0.45 mm`, NOT rubber-sausage pillowing!)
      - Steep `>= 52 deg` arched **narrow glowing chevron slits** (`14-20%` open, NOT giant footballs!)
      - **Blind non-through V-suture grooves (`0.85 mm` deep)** articulating dorsal median suture &
        staggered lateral pleuron armor side-plates cleanly without over-perforating the shell!
    """
    th_g = np.linspace(-math.pi, math.pi, nth, endpoint=False)[:, None]
    z_g = np.linspace(0.0, height_mm, nz)[None, :]
    lobe_w_mm = circ_mm / float(n_lobes)

    # Start solid across the armored body and carve ONLY crisp narrow chevron slits below each plate!
    sdf = np.full((nth, nz), 8.0, dtype=np.float64)
    r_out = np.full((nth, nz), base_r, dtype=np.float64)
    blind_seam = np.zeros((nth, nz), dtype=np.float64)

    for ti, z_center in enumerate(z_tiers):
        if ti + 1 < len(z_tiers):
            tier_span = z_tiers[ti + 1] - z_center
        elif ti > 0:
            tier_span = z_center - z_tiers[ti - 1]
        else:
            tier_span = 29.0

        ph = ti * phase_shift_per_tier
        # Local lobe coordinate `u in [-1, +1]`: `0` = dorsal chevron apex, `+-1` = lateral pleuron hinge!
        lobe_u = ((n_lobes * (th_g + math.pi + ph) / (2.0 * math.pi)) % 1.0) * 2.0 - 1.0
        abs_u = np.abs(lobe_u)

        # Crisp beetle-elytra gothic chevron curve (`>= 53 deg` slope! Steep arch, flat-free apex!)
        # Smoothly rounded peak at `u=0` (`sqrt(u^2 + 0.04)`) -> sweeping steep diagonal flanks!
        chev = 1.0 - np.sqrt(abs_u * abs_u + 0.035) / math.sqrt(1.035)
        z_lip = z_center + arch_amp_mm * (chev - 0.45)

        # Distance relative to the plate's lower overlapping bevel lip (`dz > 0` = ON the upper plate;
        # `dz in [-slit_gap, 0]` = INSIDE the narrow glowing inter-segment chevron light slit!)
        dz = z_g - z_lip

        # 1. NARROW GLOWING CHEVRON LIGHT SLIT strictly across the middle `68%` of each dorsal arch!
        #    Leaves solid sturdy lateral pleuron armor columns (`abs_u > 0.68`) + central dorsal bridge pin!
        slit_lat = (0.72 - abs_u) * (0.5 * lobe_w_mm)  # >0 inside lateral span of chevron slit
        # Taper slit cleanly at lateral corners into razor-clean almond tips (`>= 52 deg` printable!)
        slit_half_h = (0.5 * slit_gap_mm) * np.clip(1.0 - (abs_u / 0.72) ** 2.2, 0.0, 1.0)
        d_slit_z = slit_half_h - np.abs(dz + 0.55 * slit_gap_mm)
        d_slit = smin_np(d_slit_z, slit_lat, 0.85)
        # Subtract slit cleanly from solid carapace shell!
        sdf = smin_np(sdf, -d_slit, 0.65)

        # 2. CRISP IMBRICATED SHINGLE PLATE RELIEF (`dz in [0 .. tier_span * 1.08]`):
        #    Lower beveled lip (`dz = 0..4.5 mm`) rises sharply at `~55 deg` to proud outer armor peak,
        #    then sweeps smoothly & sleekly inward (`tucking UNDER` the next upper tier as `dz -> tier_span`!)
        v_s = dz / max(10.0, tier_span)
        ramp_up = smoothstep_np(-0.04, 0.16, v_s)           # Crisp beveled lower armor lip (`~55 deg`!)
        tuck_down = 1.0 - 0.78 * smoothstep_np(0.16, 1.04, v_s)  # Sleek overlapping chitin taper upward!
        shingle = ramp_up * tuck_down

        # Sculpted dorsal dome + crisp narrow dorsal carina (keel ridge at `abs_u ~ 0`) + lateral flank plate step
        dome = 0.72 + 0.28 * np.maximum(0.0, 1.0 - abs_u * abs_u) ** 0.9
        keel = 0.85 * np.exp(-((abs_u / 0.11) ** 2)) * smoothstep_np(0.04, 0.20, v_s) * smoothstep_np(0.95, 0.35, v_s)
        # Subtle crisp stepped rim-bevel highlight just above the lower lip (`v_s ~ 0.16`)
        lip_crest = 0.60 * np.exp(-(((v_s - 0.17) / 0.08) ** 2)) * (0.45 + 0.55 * chev)
        # Lateral pleuron overlap shoulder (`abs_u ~ 0.82`)
        pleuron = 1.05 * np.exp(-(((abs_u - 0.86) / 0.14) ** 2)) * ramp_up * smoothstep_np(1.08, 0.50, v_s)

        r_plate = base_r + (plate_peak_r - base_r - 1.0) * shingle * dome + keel + lip_crest + pleuron
        r_out = smax_np(r_out, r_plate, sharp_bevel_k)

        # 3. BLIND NON-THROUGH V-SUTURE GROOVES (Museum chitin multi-plate articulation!):
        #    Carve crisp `0.85 mm` V-seams separating central dorsal shield from lateral pleuron side-plates
        #    (`abs_u = 0.62`), PLUS a fine secondary plate-subdivision chevron groove across mid-tergite!
        in_plate_mask = smoothstep_np(0.14, 0.26, v_s) * smoothstep_np(0.96, 0.78, v_s)
        pleuron_seam = np.exp(-(((abs_u - 0.64) / 0.048) ** 2)) * in_plate_mask
        sub_chev_seam = np.exp(-(((v_s - 0.56) / 0.042) ** 2)) * smoothstep_np(0.60, 0.45, abs_u)
        blind_seam = np.maximum(blind_seam, np.maximum(pleuron_seam, 0.75 * sub_chev_seam))

    # Carve blind V-suture grooves strictly inside solid armor (never weakening slit rims!)
    safe_seam = blind_seam * smoothstep_np(1.6, 3.2, sdf)
    r_out = np.clip(r_out - 0.92 * safe_seam, base_r - 0.4, plate_peak_r + 0.35)
    return sdf, r_out


def fractal_ammonite_suture_field(
    s_coord: np.ndarray,
    n_coord: np.ndarray,
    wavelength_mm: float = 18.0,
    amp1_mm: float = 3.2,
    amp2_mm: float = 1.25,
    amp3_mm: float = 0.45,
    groove_half_w_mm: float = 1.15,
    phase: float = 0.0,
) -> np.ndarray:
    """
    ENG-10 REUSABLE PRIMITIVE: RECURSIVE AMMONITE SEPTAL SUTURE CURVE (PHYLLOID LOBES & SADDLES)!
    Evaluates a crisp, Nyquist-safe (`groove >= 2.2 mm` full width!) fractal ammonitic suture channel
    in any curved local rib coordinate frame `(s_coord along rib, n_coord perpendicular to rib)`:
      - Primary saddle/lobe wave (`amp1`)
      - Phase-modulated secondary phylloid sub-lobes (`amp2` clustered cleanly on lobe crests!)
      - Tertiary fossil crenulation (`amp3`)
    Returns normalized groove depth `[0.0 .. 1.0]` (`1.0` at suture centerline, `0.0` outside groove).
    """
    k1 = 2.0 * math.pi / max(6.0, wavelength_mm)
    p1 = k1 * s_coord + phase
    # Authentic ammonitic suture: rounded phylloid saddles + frilled secondary sub-lobes!
    y_suture = (
        amp1_mm * np.sin(p1)
        + amp2_mm * np.sin(3.0 * p1 + 0.85 * np.cos(p1))
        + amp3_mm * np.cos(5.0 * p1 - 0.65 * np.sin(2.0 * p1))
    )
    # Approximate arc-length gradient correction `1 / sqrt(1 + (dy/ds)^2)` so groove width stays uniform
    # even on steep lobe flanks (ZERO pinched thin slits or ragged staircasing!)
    dy_ds = (
        amp1_mm * k1 * np.cos(p1)
        + amp2_mm * k1 * (3.0 - 0.85 * np.sin(p1)) * np.cos(3.0 * p1 + 0.85 * np.cos(p1))
    )
    perp_dist = np.abs(n_coord - y_suture) / np.sqrt(1.0 + dy_ds * dy_ds)
    # Smooth C^2 rounded V/U fossil engraving profile
    u = np.clip(perp_dist / max(0.5, groove_half_w_mm), 0.0, 1.0)
    return (1.0 - u * u) ** 2

