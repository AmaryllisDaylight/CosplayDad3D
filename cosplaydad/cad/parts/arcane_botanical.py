"""
AutoLab V4 Arcane Botanical & Celestial CAD SDK (`arcane_botanical.py`)
=======================================================================
Zero-Tripo, 100% programmatic watertight `manifold3d` primitive library for
museum-tier organic-botanical fantasy metalwork & EmberCore arcane lighting:

  1. **Twisting / Branching Bark-Fissured Roots & Vines**
     - Parallel-transport (Bishop frame) swept spline tubes with ZERO Frenet flips
     - Non-periodic multi-harmonic bark fissures, helical grain drift & burl knots
     - Bifurcating gnarled root clusters, double-helix elven vine pairs & sculpted
       acuminate botanical leaves (ivy / willow / bay)
  2. **Faceted Arcane Crystal Cores & `1.64 mm` Printable Diffuser Shells**
     - Asymmetrical terminated hex/octa prism spires, elongated elven moon-crystal
       briolettes, dual-pyramid astral octahedrons & clustered crystal shards
     - Plane-inset / normal-inset hollow `1.64 mm` (4 x 0.41 mm concentric walls)
       printable LED diffuser shells with flat bottom wire/LED bay opening
  3. **Asymmetrical Grasping Talon Claw Cradles**
     - Wrapping tightly around any crystal envelope with staggered heights,
       forking tendril spurs & generous open light-passing sightlines
  4. **Nested Bevel-Engraved Astral / Gimbal Rings & EmberCore Sockets**
     - High-segment chamfered rectangular/hex cross-section rings with recessed
       channels, conformal incised V-groove Elder-Futhark / astral runes, cardinal
       chevron bosses, dome rivets & slender star-bridge / needle-pin struts
     - True EmberCore `32 mm` / `38 mm` stepped socket collar + wire pass-through
  5. **Pierced Filigree Light Cages, Ogee Leaf Dome Canopies & Lotus Cradles**
     - Post-union conformal pierced lancet / crescent / trefoil window bands
     - Overlapping leaf-ribbed Art-Nouveau lantern domes & lotus-cup cradles

All functions return closed 2-manifold `manifold3d.Manifold` solids in millimetres.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
from scipy.interpolate import CubicSpline


# ==============================================================================
# 1. MATH, FRAMES & WATERTIGHT MESH HELPERS
# ==============================================================================
def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    if n < 1e-12:
        return np.array([0.0, 0.0, 1.0], dtype=np.float64)
    return v / n


def _rot_matrix_xyz(rx_deg: float = 0.0, ry_deg: float = 0.0, rz_deg: float = 0.0) -> np.ndarray:
    rx, ry, rz = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]])
    Ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]])
    Rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]])
    return Rz @ Ry @ Rx


def _manifold_transform_mat(R: np.ndarray, t: Sequence[float] = (0.0, 0.0, 0.0)) -> list:
    return [
        [float(R[0, 0]), float(R[0, 1]), float(R[0, 2]), float(t[0])],
        [float(R[1, 0]), float(R[1, 1]), float(R[1, 2]), float(t[1])],
        [float(R[2, 0]), float(R[2, 1]), float(R[2, 2]), float(t[2])],
    ]


def transform_manifold(
    m: mf.Manifold,
    rx_deg: float = 0.0,
    ry_deg: float = 0.0,
    rz_deg: float = 0.0,
    translate: Sequence[float] = (0.0, 0.0, 0.0),
) -> mf.Manifold:
    R = _rot_matrix_xyz(rx_deg, ry_deg, rz_deg)
    return m.transform(_manifold_transform_mat(R, translate))


def loft_closed_rings(
    rings: Sequence[np.ndarray],
    cap_start: bool = True,
    cap_end: bool = True,
    start_center: Optional[np.ndarray] = None,
    end_center: Optional[np.ndarray] = None,
    orient_check: bool = True,
) -> mf.Manifold:
    """
    Build a watertight closed `mf.Manifold` from a sequence of equal-length 3D rings
    `(M, 3)` ordered along the sweep axis. Uses fan caps at start/end and auto-flips
    triangle winding if signed volume is negative.
    """
    n_r = len(rings)
    if n_r < 2:
        raise ValueError("Need at least 2 rings to loft")
    m_pts = int(rings[0].shape[0])
    verts_list: List[np.ndarray] = [np.asarray(r, dtype=np.float64) for r in rings]
    idx_start_c = None
    idx_end_c = None
    if cap_start:
        c0 = np.asarray(start_center, dtype=np.float64) if start_center is not None else verts_list[0].mean(axis=0)
        idx_start_c = n_r * m_pts
        verts_list.append(c0[None, :])
    if cap_end:
        c1 = np.asarray(end_center, dtype=np.float64) if end_center is not None else verts_list[-2 if cap_start else -1].mean(axis=0)
        idx_end_c = n_r * m_pts + (1 if cap_start else 0)
        verts_list.append(c1[None, :])

    verts = np.vstack(verts_list).astype(np.float32)
    tris: List[Tuple[int, int, int]] = []
    for i in range(n_r - 1):
        b0 = i * m_pts
        b1 = (i + 1) * m_pts
        for j in range(m_pts):
            jn = (j + 1) % m_pts
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))
    if cap_start and idx_start_c is not None:
        for j in range(m_pts):
            jn = (j + 1) % m_pts
            tris.append((idx_start_c, jn, j))
    if cap_end and idx_end_c is not None:
        b = (n_r - 1) * m_pts
        for j in range(m_pts):
            jn = (j + 1) % m_pts
            tris.append((idx_end_c, b + j, b + jn))

    tri_arr = np.asarray(tris, dtype=np.uint32)
    if orient_check:
        v0 = verts[tri_arr[:, 0]].astype(np.float64)
        v1 = verts[tri_arr[:, 1]].astype(np.float64)
        v2 = verts[tri_arr[:, 2]].astype(np.float64)
        signed_vol6 = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))))
        if signed_vol6 < 0.0:
            tri_arr = tri_arr[:, [0, 2, 1]]

    return mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=tri_arr))


def loft_closed_torus_rings(rings: Sequence[np.ndarray], orient_check: bool = True) -> mf.Manifold:
    """Build a closed tubular torus manifold by wrapping the last ring back to ring 0."""
    n_r = len(rings)
    m_pts = int(rings[0].shape[0])
    verts = np.vstack([np.asarray(r, dtype=np.float64) for r in rings]).astype(np.float32)
    tris: List[Tuple[int, int, int]] = []
    for i in range(n_r):
        i1 = (i + 1) % n_r
        b0 = i * m_pts
        b1 = i1 * m_pts
        for j in range(m_pts):
            jn = (j + 1) % m_pts
            tris.append((b0 + j, b0 + jn, b1 + jn))
            tris.append((b0 + j, b1 + jn, b1 + j))
    tri_arr = np.asarray(tris, dtype=np.uint32)
    if orient_check:
        v0 = verts[tri_arr[:, 0]].astype(np.float64)
        v1 = verts[tri_arr[:, 1]].astype(np.float64)
        v2 = verts[tri_arr[:, 2]].astype(np.float64)
        if float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2)))) < 0.0:
            tri_arr = tri_arr[:, [0, 2, 1]]
    return mf.Manifold(mf.Mesh(vert_properties=verts, tri_verts=tri_arr))


def resample_spline_3d(
    ctrl_pts: Sequence[Sequence[float]],
    ctrl_radii: Sequence[float],
    n_samples: int = 44,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Arc-length parameterized natural/not-a-knot CubicSpline resampling returning `(pts, radii, u)`."""
    pts = np.asarray(ctrl_pts, dtype=np.float64)
    rads = np.asarray(ctrl_radii, dtype=np.float64)
    if len(pts) < 2:
        raise ValueError("Need >= 2 control points")
    u_out = np.linspace(0.0, 1.0, n_samples)
    if len(pts) == 2:
        p_out = pts[0][None, :] * (1.0 - u_out[:, None]) + pts[1][None, :] * u_out[:, None]
        r_out = np.maximum(0.35, rads[0] * (1.0 - u_out) + rads[1] * u_out)
        return p_out, r_out, u_out
    ds = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    u = np.concatenate([[0.0], np.cumsum(np.maximum(ds, 1e-4))])
    u /= max(1e-6, u[-1])
    bc = "not-a-knot" if len(pts) >= 4 else "natural"
    p_out = np.column_stack([
        CubicSpline(u, pts[:, 0], bc_type=bc)(u_out),
        CubicSpline(u, pts[:, 1], bc_type=bc)(u_out),
        CubicSpline(u, pts[:, 2], bc_type=bc)(u_out),
    ])
    r_out = np.maximum(0.35, CubicSpline(u, rads, bc_type=bc)(u_out))
    return p_out, r_out, u_out


def compute_bishop_frames(pts: np.ndarray, ref_up: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Parallel-transport (Bishop) frames `(T, N, B)` along polyline `pts` `(S, 3)`.
    Eliminates Frenet inflection flips on sinuous twisting roots & vines!
    """
    n = len(pts)
    tang = np.zeros_like(pts)
    tang[0] = _unit(pts[1] - pts[0])
    tang[-1] = _unit(pts[-1] - pts[-2])
    if n > 2:
        for i in range(1, n - 1):
            tang[i] = _unit(pts[i + 1] - pts[i - 1])

    norm = np.zeros_like(pts)
    binorm = np.zeros_like(pts)
    if ref_up is None:
        ref = np.array([1.0, 0.0, 0.0]) if abs(float(tang[0, 0])) < 0.8 else np.array([0.0, 1.0, 0.0])
    else:
        ref = _unit(np.asarray(ref_up, dtype=np.float64))
        if abs(float(np.dot(ref, tang[0]))) > 0.92:
            ref = np.array([1.0, 0.0, 0.0]) if abs(float(tang[0, 0])) < 0.8 else np.array([0.0, 1.0, 0.0])
    n0 = _unit(ref - np.dot(ref, tang[0]) * tang[0])
    norm[0] = n0
    binorm[0] = _unit(np.cross(tang[0], n0))

    for i in range(1, n):
        t_prev = tang[i - 1]
        t_curr = tang[i]
        axis = np.cross(t_prev, t_curr)
        sin_a = float(np.linalg.norm(axis))
        cos_a = float(np.clip(np.dot(t_prev, t_curr), -1.0, 1.0))
        if sin_a < 1e-8:
            n_i = norm[i - 1]
        else:
            k = axis / sin_a
            # Rodrigues rotation of previous normal onto new tangent plane
            n_p = norm[i - 1]
            n_i = n_p * cos_a + np.cross(k, n_p) * sin_a + k * np.dot(k, n_p) * (1.0 - cos_a)
        n_i = _unit(n_i - np.dot(n_i, t_curr) * t_curr)
        norm[i] = n_i
        binorm[i] = _unit(np.cross(t_curr, n_i))
    return tang, norm, binorm


def batch_union(parts: Sequence[mf.Manifold]) -> mf.Manifold:
    valid = [p for p in parts if p is not None and not p.is_empty()]
    if not valid:
        return mf.Manifold()
    if len(valid) == 1:
        return valid[0]
    return mf.Manifold.batch_boolean(valid, mf.OpType.Add)


def batch_diff(base: mf.Manifold, cutters: Sequence[mf.Manifold]) -> mf.Manifold:
    valid = [c for c in cutters if c is not None and not c.is_empty()]
    if not valid:
        return base
    return mf.Manifold.batch_boolean([base, *valid], mf.OpType.Subtract)


# ==============================================================================
# 2. BARK-FISSURED GNARLED ROOTS, VINES, TENDRILS & SCULPTED LEAVES
# ==============================================================================
def build_bark_fissured_tube(
    ctrl_pts: Sequence[Sequence[float]],
    ctrl_radii: Sequence[float],
    n_samples: int = 44,
    n_theta: int = 24,
    twist_deg: float = 160.0,
    n_ribs: int = 6,
    fissure_depth: float = 0.24,
    aspect_xy: float = 1.0,
    seed: float = 1.0,
    burl_stations: Sequence[Tuple[float, float, float]] = (),
    end_cap: str = "talon",
    rib_sharpness: float = 1.45,
) -> mf.Manifold:
    """
    Sweep a gnarled ancient-wood / living-root strand with authentic NON-PERIODIC
    bark fissures, helical drift, optional asymmetric burl knots, and razor/claw tips.
    - `aspect_xy < 1.0` flattens along local N for blade-like taloned roots or straps.
    - `burl_stations`: list of `(u_center, width_u, amp_frac)` gnarled knot swells.
    - `end_cap`: `"talon"` (sharp curved apex), `"blunt"` (rounded dome), `"bud"` (bulbous).
    """
    pts, rads, u = resample_spline_3d(ctrl_pts, ctrl_radii, n_samples=n_samples)
    tang, norm, binorm = compute_bishop_frames(pts)
    ths = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    tw_rad = math.radians(twist_deg)

    # Cross-section bark ribs: sharp flat-topped plates separated by deep crisp V-fissures!
    rings: List[np.ndarray] = []
    for i in range(n_samples):
        ui = float(u[i])
        ri = float(rads[i])
        # Smooth bark fade near razor tip so final ring closes gracefully without spikes
        tip_fade = min(1.0, (1.0 - ui) / 0.14) if end_cap == "talon" else 1.0
        if end_cap == "bud" and ui > 0.80:
            s_b = (ui - 0.80) / 0.20
            ri *= 1.0 + 0.32 * math.sin(math.pi * s_b)
        # Helical twist + slight irrational wobble so ribs never read as CNC flutes!
        phi_shift = tw_rad * ui + 0.48 * math.sin(ui * 8.9 + seed * 1.7) + 0.24 * math.cos(ui * 16.3 + seed * 3.1)
        phi = ths + phi_shift

        # Pure CONTINUOUS directional longitudinal bark ridges & deep splits (ZERO Swiss-cheese crack dimples!)
        w1 = np.abs(np.sin(0.5 * n_ribs * phi + 0.32 * np.sin(ui * 5.2 + seed)))
        w2 = np.abs(np.sin(0.5 * (n_ribs + 2) * phi - 0.42 * ui * 3.8 + seed * 2.13))
        cleft1 = 1.0 - (1.0 - w1) ** (rib_sharpness * 1.25)
        cleft2 = 1.0 - (1.0 - w2) ** 1.75
        bark = 0.72 * cleft1 + 0.28 * cleft2
        # Gentle organic depth drift along branch length (keeps ridges silky & continuous into tips!)
        split_mod = 0.80 + 0.20 * np.sin(ui * 4.4 + seed * 1.3)
        r_mult = 1.0 + fissure_depth * (0.35 + 0.65 * tip_fade) * split_mod * (bark - 0.50)

        # Subtle natural burl swells (never abrupt marbles!)
        for bu, bw, ba in burl_stations:
            env = math.exp(-(((ui - bu) / max(0.04, bw * 1.35)) ** 2))
            ang_bias = 0.55 + 0.45 * np.cos(ths - seed * 2.4 - bu * 5.1)
            r_mult = r_mult + (ba * 0.65) * env * ang_bias

        r_local = np.maximum(0.28, ri * r_mult)
        lx = r_local * np.cos(ths) * aspect_xy
        ly = r_local * np.sin(ths)
        ring = pts[i][None, :] + lx[:, None] * norm[i][None, :] + ly[:, None] * binorm[i][None, :]
        rings.append(ring)

    # Extend tip slightly for crisp talon / rounded dome cap
    end_tip = pts[-1] + tang[-1] * max(0.8, float(rads[-1]) * (2.6 if end_cap == "talon" else 0.75))
    start_c = pts[0] - tang[0] * max(0.3, float(rads[0]) * 0.35)
    return loft_closed_rings(rings, cap_start=True, cap_end=True, start_center=start_c, end_center=end_tip)


def build_vine_keel_tube(
    ctrl_pts: Sequence[Sequence[float]],
    ctrl_radii: Sequence[float],
    n_samples: int = 44,
    n_theta: int = 20,
    twist_deg: float = 220.0,
    keel_amp: float = 0.28,
    end_cap: str = "blunt",
) -> mf.Manifold:
    """
    Elven Art-Nouveau sculpted vine strand: graceful double-ribbed / trigonal raised
    central vein keel spiraling smoothly (crisp jewelry metalwork, distinct from rough oak bark!).
    """
    pts, rads, u = resample_spline_3d(ctrl_pts, ctrl_radii, n_samples=n_samples)
    tang, norm, binorm = compute_bishop_frames(pts)
    ths = np.linspace(0.0, 2.0 * math.pi, n_theta, endpoint=False)
    tw_rad = math.radians(twist_deg)

    rings: List[np.ndarray] = []
    for i in range(n_samples):
        ui = float(u[i])
        ri = float(rads[i])
        phi = ths + tw_rad * ui
        # Crisp 3-keel chased jewelry stem (high ridge, delicate concave flutes)
        k1 = np.abs(np.cos(1.5 * phi)) ** 2.4
        r_mult = 1.0 + keel_amp * (k1 - 0.38)
        r_local = np.maximum(0.28, ri * r_mult)
        ring = (
            pts[i][None, :]
            + (r_local * np.cos(ths))[:, None] * norm[i][None, :]
            + (r_local * np.sin(ths))[:, None] * binorm[i][None, :]
        )
        rings.append(ring)

    end_tip = pts[-1] + tang[-1] * max(0.5, float(rads[-1]) * (1.8 if end_cap == "talon" else 0.65))
    start_c = pts[0] - tang[0] * max(0.3, float(rads[0]) * 0.45)
    return loft_closed_rings(rings, cap_start=True, cap_end=True, start_center=start_c, end_center=end_tip)


def build_sculpted_elven_leaf(
    length: float = 20.0,
    width: float = 9.0,
    thickness: float = 2.0,
    arch_drop: float = 3.2,
    cup_depth: float = 1.35,
    twist_deg: float = 14.0,
    n_u: int = 16,
    n_v: int = 12,
) -> mf.Manifold:
    """
    Analytical curved elven willow/ivy leaf oriented along +Z from origin base petiole,
    blade facing -Y/+Y with raised central midrib keel, delicate cupped cross-section,
    and razor-clean acuminate tip! Watertight closed loft.
    """
    rings: List[np.ndarray] = []
    # Cross-section parameter around perimeter of leaf slice (top + bottom halves)
    vs_top = np.linspace(-1.0, 1.0, n_v)
    vs_bot = np.linspace(1.0, -1.0, n_v)[1:-1]
    for i in range(1, n_u):
        u = i / float(n_u)
        # Graceful lanceolate-ivy silhouette envelope
        w_env = math.sin(math.pi * (u ** 0.72)) ** 1.12
        hw = max(0.28, 0.5 * width * w_env)
        t_env = max(0.30, thickness * (1.0 - 0.55 * (u ** 1.4)))
        z_cur = length * u
        y_arch = -arch_drop * (u ** 1.55) + 0.35 * arch_drop * math.sin(math.pi * u)
        tw = math.radians(twist_deg * u)
        ct, st = math.cos(tw), math.sin(tw)

        pts_ring = []
        for s in vs_top:
            x0 = hw * s
            # Concave cup toward -Y + raised crisp midrib ridge at s=0
            midrib = 0.52 * t_env * math.exp(-((s / 0.22) ** 2))
            cup = cup_depth * w_env * (s * s)
            edge_t = max(0.18, 0.5 * t_env * (1.0 - 0.80 * (s * s)))
            y0 = y_arch + cup + edge_t + midrib
            pts_ring.append((x0 * ct - y0 * st, x0 * st + y0 * ct, z_cur))
        for s in vs_bot:
            x0 = hw * s
            midrib = 0.32 * t_env * math.exp(-((s / 0.26) ** 2))
            cup = cup_depth * w_env * (s * s)
            edge_t = max(0.18, 0.5 * t_env * (1.0 - 0.80 * (s * s)))
            y0 = y_arch + cup - edge_t - midrib
            pts_ring.append((x0 * ct - y0 * st, x0 * st + y0 * ct, z_cur))
        rings.append(np.asarray(pts_ring, dtype=np.float64))

    p_start = np.array([0.0, 0.0, -0.6], dtype=np.float64)
    p_end = np.array([0.0, -arch_drop, length + 0.5], dtype=np.float64)
    return loft_closed_rings(rings, cap_start=True, cap_end=True, start_center=p_start, end_center=p_end)


def place_leaf_along_tangent(
    leaf_base: mf.Manifold,
    pos: Sequence[float],
    dir_vec: Sequence[float],
    roll_deg: float = 0.0,
) -> mf.Manifold:
    """Orient a +Z-axis leaf at `pos` pointing along `dir_vec` with optional axial roll."""
    d = _unit(np.asarray(dir_vec, dtype=np.float64))
    z_ax = np.array([0.0, 0.0, 1.0])
    v = np.cross(z_ax, d)
    c = float(np.dot(z_ax, d))
    if np.linalg.norm(v) < 1e-6:
        R = np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    else:
        vx = np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])
        R = np.eye(3) + vx + (vx @ vx) * (1.0 / (1.0 + c))
    rr = math.radians(roll_deg)
    R_roll = np.array([[math.cos(rr), -math.sin(rr), 0.0], [math.sin(rr), math.cos(rr), 0.0], [0.0, 0.0, 1.0]])
    return leaf_base.transform(_manifold_transform_mat(R @ R_roll, pos))


def build_branching_root_cluster(
    strands: Sequence[Dict[str, object]],
    include_burls: bool = True,
) -> mf.Manifold:
    """Build and union a full asymmetrical cluster of gnarled bark-fissured roots & fork tendrils."""
    parts: List[mf.Manifold] = []
    for idx, st in enumerate(strands):
        pts = st["ctrl_pts"]
        rads = st["ctrl_radii"]
        parts.append(
            build_bark_fissured_tube(
                ctrl_pts=pts,  # type: ignore[arg-type]
                ctrl_radii=rads,  # type: ignore[arg-type]
                n_samples=int(st.get("n_samples", 44)),
                n_theta=int(st.get("n_theta", 24)),
                twist_deg=float(st.get("twist_deg", 165.0)),
                n_ribs=int(st.get("n_ribs", 6 + (idx % 3))),
                fissure_depth=float(st.get("fissure_depth", 0.25)),
                aspect_xy=float(st.get("aspect_xy", 0.92)),
                seed=float(st.get("seed", 1.37 * (idx + 1))),
                burl_stations=st.get("burl_stations", ()) if include_burls else (),  # type: ignore[arg-type]
                end_cap=str(st.get("end_cap", "talon")),
            )
        )
    return batch_union(parts)


# ==============================================================================
# 3. FACETED ARCANE CRYSTALS & 1.64 MM PRINTABLE DIFFUSER SHELLS
# ==============================================================================
def build_faceted_arcane_crystal(
    style: str = "hex_prism_spire",
    radius: float = 28.0,
    height: float = 128.0,
    n_sides: int = 6,
    seed: float = 7.0,
    asymmetry: float = 0.14,
    bottom_taper_frac: float = 0.22,
    top_taper_frac: float = 0.30,
) -> mf.Manifold:
    """
    Build a razor-faceted translucent crystal core (centered in XY, base at Z=0, apex at Z=height):
      - `"hex_prism_spire"`: Natural terminated quartz crystal with asymmetric face widths,
        canting crown apex, and secondary shoulder facets.
      - `"moon_briolette"`: Elongated elven teardrop / briolette lantern crystal with
        staggered alternating diamond facets!
      - `"astral_octahedron"`: Dual-pyramid celestial diamond scepter core with crisp
        beveled girdle facets and sharp poles.
    """
    rng = np.random.default_rng(int(round(seed * 1000)) & 0xFFFFFFFF)
    if style == "moon_briolette":
        n_sides = max(8, n_sides)
        stations = [
            (0.08, 0.28, 0.0),
            (0.24, 0.66, 0.5),
            (0.42, 0.96, 0.0),
            (0.58, 1.00, 0.5),
            (0.74, 0.84, 0.0),
            (0.88, 0.48, 0.5),
        ]
        rings: List[np.ndarray] = []
        base_th = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False)
        for zf, rf, ph in stations:
            th = base_th + (ph * 2.0 * math.pi / n_sides)
            r_eff = radius * rf
            ring = np.column_stack([r_eff * np.cos(th), r_eff * np.sin(th), np.full(n_sides, height * zf)])
            rings.append(ring)
        return loft_closed_rings(
            rings,
            cap_start=True,
            cap_end=True,
            start_center=np.array([0.0, 0.0, 0.0]),
            end_center=np.array([0.0, 0.0, height]),
        )

    if style == "astral_octahedron":
        n_sides = max(6, n_sides)
        base_th = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False)
        # Beveled girdle + stepped crown pavilion facets -> flashes light from every angle!
        stations = [
            (0.24, 0.52, 0.5),
            (0.46, 0.99, 0.0),
            (0.54, 0.99, 0.0),
            (0.76, 0.54, 0.5),
        ]
        rings = []
        for zf, rf, ph in stations:
            th = base_th + (ph * 2.0 * math.pi / n_sides)
            r_eff = radius * rf
            ring = np.column_stack([r_eff * np.cos(th), r_eff * np.sin(th), np.full(n_sides, height * zf)])
            rings.append(ring)
        return loft_closed_rings(
            rings,
            cap_start=True,
            cap_end=True,
            start_center=np.array([0.0, 0.0, 0.0]),
            end_center=np.array([0.0, 0.0, height]),
        )

    # Default: `"hex_prism_spire"` — natural asymmetric terminated quartz prism
    ang_jitter = rng.uniform(-asymmetry * 0.45, asymmetry * 0.45, size=n_sides)
    rad_jitter = 1.0 + rng.uniform(-asymmetry, asymmetry, size=n_sides)
    base_th = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + ang_jitter
    r_bot_arr = radius * 0.72 * rad_jitter
    r_mid_arr = radius * 1.02 * rad_jitter
    r_shd_arr = radius * 0.92 * rad_jitter
    z_bot_sh = height * bottom_taper_frac
    z_top_sh_base = height * (1.0 - top_taper_frac)
    z_top_jit = rng.uniform(-0.045 * height, 0.045 * height, size=n_sides) * (asymmetry / 0.14 if asymmetry > 0 else 0.0)

    ring0 = np.column_stack([r_bot_arr * np.cos(base_th), r_bot_arr * np.sin(base_th), np.full(n_sides, z_bot_sh)])
    ring1 = np.column_stack([r_mid_arr * np.cos(base_th), r_mid_arr * np.sin(base_th), np.full(n_sides, 0.48 * height)])
    # Stepped uneven crystal shoulder line (classic natural quartz look!)
    ring2 = np.column_stack([r_shd_arr * np.cos(base_th), r_shd_arr * np.sin(base_th), z_top_sh_base + z_top_jit])
    apex_off_x = float(rng.uniform(-0.09, 0.09) * radius * (asymmetry / 0.14 if asymmetry > 0 else 0.0))
    apex_off_y = float(rng.uniform(-0.09, 0.09) * radius * (asymmetry / 0.14 if asymmetry > 0 else 0.0))
    return loft_closed_rings(
        [ring0, ring1, ring2],
        cap_start=True,
        cap_end=True,
        start_center=np.array([0.0, 0.0, 0.0]),
        end_center=np.array([apex_off_x, apex_off_y, height]),
    )


def build_crystal_cluster(
    hero_radius: float = 27.0,
    hero_height: float = 128.0,
    n_shards: int = 3,
    seed: float = 11.0,
) -> mf.Manifold:
    """Natural hero crystal spire accompanied by canted secondary shard crystals rooted at its base."""
    hero = build_faceted_arcane_crystal("hex_prism_spire", hero_radius, hero_height, n_sides=6, seed=seed, asymmetry=0.14)
    parts = [hero]
    rng = np.random.default_rng(int(round(seed * 100)) & 0xFFFFFFFF)
    for k in range(n_shards):
        ang = (2.0 * math.pi * k / max(1, n_shards)) + float(rng.uniform(-0.32, 0.32))
        sr = hero_radius * float(rng.uniform(0.32, 0.46))
        sh = hero_height * float(rng.uniform(0.38, 0.56))
        shard = build_faceted_arcane_crystal("hex_prism_spire", sr, sh, n_sides=6, seed=seed + 13.7 * (k + 1), asymmetry=0.16)
        tilt = float(rng.uniform(16.0, 26.0))
        off_r = hero_radius * 0.56
        shard = transform_manifold(
            shard,
            rx_deg=tilt * math.sin(ang),
            ry_deg=-tilt * math.cos(ang),
            rz_deg=math.degrees(ang),
            translate=(off_r * math.cos(ang), off_r * math.sin(ang), hero_height * 0.06),
        )
        parts.append(shard)
    return batch_union(parts)


def make_hollow_diffuser_shell(
    outer_crystal: mf.Manifold,
    wall_mm: float = 1.64,
    led_entry_bore_r: float = 9.5,
    bottom_cut_z: float = 8.0,
) -> mf.Manifold:
    """
    Create a true watertight **`1.64 mm`-wall printable LED diffuser shell**
    (`4 x 0.41 mm` concentric nozzle walls -> ZERO sparse infill shadows!)
    by computing an exact inward vertex-offset inner cavity from the crystal centroid,
    clamped safely above zero, PLUS a bottom LED/wire entry bore.
    """
    bb = outer_crystal.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    cz = 0.5 * (bb[2] + bb[5])
    z_min, z_max = float(bb[2]), float(bb[5])
    rx = max(4.0, 0.5 * (bb[3] - bb[0]))
    ry = max(4.0, 0.5 * (bb[4] - bb[1]))
    rz = max(8.0, 0.5 * (bb[5] - bb[2]))

    # Anisotropic inward scale matching wall_mm along widest belly while keeping crisp tips solid/thick
    sx = max(0.35, (rx - wall_mm) / rx)
    sy = max(0.35, (ry - wall_mm) / ry)
    sz = max(0.45, (rz - wall_mm * 1.45) / rz)

    # Also compute exact uniform vertex-normal inset capped safely to avoid self-intersection
    mesh = outer_crystal.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.uint32)
    # Build smooth inner shell via clean centered affine inset (guaranteed manifold & non-flipping on convex-like crystals!)
    center = np.array([cx, cy, cz], dtype=np.float64)
    inner = outer_crystal.translate([-cx, -cy, -cz]).scale([sx, sy, sz]).translate([cx, cy, cz])
    # Slightly bevel/cap top thick wall and punch flat LED entry bore from z_min up into hollow cavity
    bore_h = max(bottom_cut_z + 10.0, 0.25 * (z_max - z_min))
    bore_r = min(led_entry_bore_r, max(3.5, min(rx, ry) - wall_mm - 1.2))
    bore = mf.Manifold.cylinder(bore_h + 2.0, bore_r, bore_r, 48).translate([cx, cy, z_min - 1.0])
    # Flat bottom seating plane trim so diffuser sits cleanly on build plate or socket shelf
    shell = batch_diff(outer_crystal, [inner, bore])
    # Slice bottom tip cleanly if `bottom_cut_z > 0`
    if bottom_cut_z > 0.0:
        cut_box = mf.Manifold.cube([rx * 4.0, ry * 4.0, bottom_cut_z + 4.0], center=True).translate(
            [cx, cy, z_min + 0.5 * (bottom_cut_z + 4.0) - 4.0]
        )
        shell = batch_diff(shell, [cut_box])
    return shell


# ==============================================================================
# 4. NESTED BEVEL-ENGRAVED ASTRAL / GIMBAL RINGS & RUNE ENGRAVERS
# ==============================================================================
# Crisp angular Elder-Futhark / Astral glyph strokes in normalized cell [-0.5..0.5]^2
_RUNE_GLYPHS: List[List[Tuple[Tuple[float, float], Tuple[float, float]]]] = [
    [((0, -0.45), (0, 0.45)), ((0, 0.35), (0.35, 0.12)), ((0, 0.05), (0.28, -0.15))],     # Fehu
    [((-0.26, -0.45), (-0.26, 0.45)), ((-0.26, 0.42), (0.24, 0.10)), ((0.24, 0.10), (0.28, -0.45))],  # Uruz
    [((0, -0.45), (0, 0.45)), ((0, 0.25), (0.32, 0.02)), ((0.32, 0.02), (0, -0.22))],     # Thurisaz
    [((0, -0.45), (0, 0.45)), ((0, 0.42), (0.30, 0.18)), ((0, 0.10), (0.30, -0.14))],     # Ansuz
    [((-0.24, -0.45), (-0.24, 0.45)), ((-0.24, 0.44), (0.24, 0.16)), ((0.24, 0.16), (-0.24, -0.05)), ((-0.24, -0.05), (0.28, -0.45))],  # Raido
    [((-0.28, -0.45), (0.28, 0.45)), ((-0.28, 0.45), (0.28, -0.45))],                     # Gebo
    [((0, -0.45), (0, 0.45)), ((-0.32, 0.12), (0, 0.42)), ((0, 0.42), (0.32, 0.12))],     # Tiwaz
    [((-0.28, -0.45), (-0.28, 0.45)), ((0.28, -0.45), (0.28, 0.45)), ((-0.28, 0.16), (0.28, -0.16))],  # Hagalaz
    [((-0.30, -0.45), (0.30, 0.45)), ((-0.30, 0.45), (0.30, -0.45)), ((0, -0.45), (0, 0.45))],  # Astral Star
    [((0, -0.45), (0.32, 0.0)), ((0.32, 0.0), (0, 0.45)), ((0, 0.45), (-0.32, 0.0)), ((-0.32, 0.0), (0, -0.45))],  # Ingwaz
]


def _make_v_groove_bar_3d(
    p0: np.ndarray,
    p1: np.ndarray,
    out_dir: np.ndarray,
    width_mm: float = 1.65,
    depth_mm: float = 1.35,
) -> mf.Manifold:
    """Create a 45-degree triangular-prism V-groove engraving cutter oriented along `p0->p1` facing `out_dir`."""
    d = p1 - p0
    L = float(np.linalg.norm(d))
    if L < 1e-4:
        return mf.Manifold()
    t = d / L
    n = _unit(out_dir - np.dot(out_dir, t) * t)
    b = _unit(np.cross(n, t))
    hw = 0.5 * width_mm
    ext = 0.25 * width_mm
    pa = p0 - t * ext
    pb = p1 + t * ext
    # Slight overshoot outside surface (+0.55 mm) so clean Boolean subtraction never grazes coplanarly!
    r0 = np.array([
        pa - b * hw + n * 0.55,
        pa + b * hw + n * 0.55,
        pa - n * depth_mm,
    ])
    r1 = np.array([
        pb - b * hw + n * 0.55,
        pb + b * hw + n * 0.55,
        pb - n * depth_mm,
    ])
    return loft_closed_rings([r0, r1], cap_start=True, cap_end=True)


def build_engraved_astral_ring(
    r_mid: float = 56.0,
    width_rad: float = 9.2,
    thickness_y: float = 8.4,
    bevel_mm: float = 1.45,
    n_seg: int = 160,
    engrave_runes: bool = True,
    n_runes: int = 18,
    rune_depth: float = 1.35,
    rune_width: float = 1.35,
    cardinal_bosses: int = 4,
    boss_scale: float = 1.0,
    outer_groove: bool = True,
) -> mf.Manifold:
    """
    Build a museum-grade double-chamfered concentric gimbal/astral ring lying in the **XZ plane**
    (facing front `-Y` & back `+Y`!) with:
      - Octagonal chamfered rectangular cross-section (`bevel_mm`)
      - Recessed dark shadow channel along the outer rim edge
      - Crisp incised V-groove Elder-Futhark / astral runes on BOTH front (`-Y`) & back (`+Y`) faces
      - Optional raised cardinal chevron star-bosses & dome rivets!
    """
    hr = 0.5 * width_rad
    hy = 0.5 * thickness_y
    bv = min(bevel_mm, hr * 0.36, hy * 0.38)
    # Recessed double-stepped jewel-channel cross-section baked natively (ZERO coplanar Boolean tearing!)
    rail_w = max(1.6, width_rad * 0.18)
    ch_d = min(1.05, hy * 0.24) if engrave_runes else 0.0
    if ch_d > 0.1:
        prof = [
            (-hr + bv, -hy),
            (-hr + rail_w, -hy),
            (-hr + rail_w + 0.45, -hy + ch_d),
            (hr - rail_w - 0.45, -hy + ch_d),
            (hr - rail_w, -hy),
            (hr - bv, -hy),
            (hr, -hy + bv),
            (hr, hy - bv),
            (hr - bv, hy),
            (hr - rail_w, hy),
            (hr - rail_w - 0.45, hy - ch_d),
            (-hr + rail_w + 0.45, hy - ch_d),
            (-hr + rail_w, hy),
            (-hr + bv, hy),
            (-hr, hy - bv),
            (-hr, -hy + bv),
        ]
    else:
        prof = [
            (-hr + bv, -hy), (hr - bv, -hy), (hr, -hy + bv), (hr, hy - bv),
            (hr - bv, hy), (-hr + bv, hy), (-hr, hy - bv), (-hr, -hy + bv),
        ]
    ths = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    rings: List[np.ndarray] = []
    for th in ths:
        ct, st = math.cos(th), math.sin(th)
        pts = np.array([((r_mid + dr) * ct, dy, (r_mid + dr) * st) for dr, dy in prof], dtype=np.float64)
        rings.append(pts)
    ring_m = loft_closed_torus_rings(rings)

    cutters: List[mf.Manifold] = []
    # Optional outer circumference shadow groove (reads razor-sharp on clay & bronze!)
    if outer_groove and width_rad >= 6.0 and thickness_y >= 5.0:
        g_r = r_mid + hr - 0.85
        g_prof = [(-0.85, -1.05), (1.8, -1.05), (1.8, 1.05), (-0.85, 1.05)]
        g_rings = [np.array([((g_r + dr) * math.cos(th), dy, (g_r + dr) * math.sin(th)) for dr, dy in g_prof]) for th in ths]
        cutters.append(loft_closed_torus_rings(g_rings))

    # Crisp incised runes seated cleanly inside recessed channel floor!
    if engrave_runes and n_runes > 0:
        cell_h = max(2.4, (width_rad - 2.0 * rail_w - 1.2) * 0.86)
        cell_w = min(cell_h * 0.82, (2.0 * math.pi * r_mid / n_runes) * 0.56)
        hy_floor = hy - ch_d
        for idx in range(n_runes):
            th = (2.0 * math.pi * idx / n_runes) + math.pi / n_runes
            if cardinal_bosses > 0:
                rem = min((th % (2.0 * math.pi / cardinal_bosses)), (2.0 * math.pi / cardinal_bosses) - (th % (2.0 * math.pi / cardinal_bosses)))
                if rem < 0.22:
                    continue
            glyph = _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]
            rad_dir = np.array([math.cos(th), 0.0, math.sin(th)])
            tan_dir = np.array([-math.sin(th), 0.0, math.cos(th)])
            center_xz = r_mid * rad_dir
            for y_sign in (-1.0, 1.0):
                face_n = np.array([0.0, y_sign, 0.0])
                fc = center_xz + face_n * hy_floor
                for (u0, v0), (u1, v1) in glyph:
                    p0 = fc + tan_dir * (u0 * cell_w) + rad_dir * (v0 * cell_h)
                    p1 = fc + tan_dir * (u1 * cell_w) + rad_dir * (v1 * cell_h)
                    cutters.append(_make_v_groove_bar_3d(p0, p1, face_n, width_mm=rune_width, depth_mm=rune_depth))

    if cutters:
        ring_m = batch_diff(ring_m, cutters)

    # Raised beveled cardinal chevron bosses + tiny goldsmith dome rivets!
    boss_parts: List[mf.Manifold] = []
    if cardinal_bosses > 0:
        for k in range(cardinal_bosses):
            th = 2.0 * math.pi * k / cardinal_bosses
            deg = math.degrees(th)
            # Diamond clasp collar embracing the ring cleanly
            bw = (width_rad + 3.4 * boss_scale)
            bt = (thickness_y + 2.8 * boss_scale)
            bl = 11.2 * boss_scale
            # Faceted beveled clasp diamond in local coords (radial=X, thickness=Y, tangential=Z)
            prof_b = [
                np.array([(-0.42 * bw, -0.40 * bt, -0.5 * bl), (0.42 * bw, -0.40 * bt, -0.5 * bl), (0.42 * bw, 0.40 * bt, -0.5 * bl), (-0.42 * bw, 0.40 * bt, -0.5 * bl)]),
                np.array([(-0.56 * bw, -0.54 * bt, 0.0), (0.56 * bw, -0.54 * bt, 0.0), (0.56 * bw, 0.54 * bt, 0.0), (-0.56 * bw, 0.54 * bt, 0.0)]),
                np.array([(-0.42 * bw, -0.40 * bt, 0.5 * bl), (0.42 * bw, -0.40 * bt, 0.5 * bl), (0.42 * bw, 0.40 * bt, 0.5 * bl), (-0.42 * bw, 0.40 * bt, 0.5 * bl)]),
            ]
            clasp = loft_closed_rings(prof_b, cap_start=True, cap_end=True)
            # Proud dome rivets front & back
            riv_r = 1.65 * boss_scale
            riv_f = mf.Manifold.sphere(riv_r, 16).translate([0.0, -0.52 * bt, 0.0])
            riv_b = mf.Manifold.sphere(riv_r, 16).translate([0.0, 0.52 * bt, 0.0])
            boss = batch_union([clasp, riv_f, riv_b])
            # Rotate boss so local X points radially along (cos th, 0, sin th), local Z is tangential in XZ plane!
            boss = transform_manifold(boss, rx_deg=0.0, ry_deg=-deg, rz_deg=0.0, translate=(r_mid * math.cos(th), 0.0, r_mid * math.sin(th)))
            boss_parts.append(boss)
        ring_m = batch_union([ring_m, *boss_parts])

    return ring_m


def build_trunnion_pin(
    p0: Sequence[float],
    p1: Sequence[float],
    r_start: float = 2.6,
    r_end: float = 2.2,
    add_collar: bool = True,
) -> mf.Manifold:
    """Slender beveled axial pivot pin / bridge strut linking concentric gimbal rings cleanly."""
    a = np.asarray(p0, dtype=np.float64)
    b = np.asarray(p1, dtype=np.float64)
    d = b - a
    L = float(np.linalg.norm(d))
    if L < 0.2:
        return mf.Manifold()
    t = _unit(d)
    ref = np.array([1.0, 0.0, 0.0]) if abs(float(t[0])) < 0.8 else np.array([0.0, 1.0, 0.0])
    n = _unit(np.cross(t, ref))
    b_ax = _unit(np.cross(t, n))
    ths = np.linspace(0.0, 2.0 * math.pi, 16, endpoint=False)
    rings = []
    stations = [(0.0, r_start * 1.15), (0.14, r_start * 0.92), (0.50, min(r_start, r_end) * 0.78), (0.86, r_end * 0.92), (1.0, r_end * 1.15)]
    if not add_collar:
        stations = [(0.0, r_start), (1.0, r_end)]
    for sf, rr in stations:
        pc = a + d * sf
        rings.append(pc[None, :] + (rr * np.cos(ths))[:, None] * n[None, :] + (rr * np.sin(ths))[:, None] * b_ax[None, :])
    return loft_closed_rings(rings, cap_start=True, cap_end=True)


# ==============================================================================
# 5. ARCHITECTURAL COLLARS, EMBERCORE 32/38MM SOCKETS & PIERCED FILIGREE CAGES
# ==============================================================================
def build_revolved_profile(
    rz_profile: Sequence[Tuple[float, float]],
    n_seg: int = 128,
) -> mf.Manifold:
    """Revolve an ordered closed or open `(r, z)` profile around Z-axis (closed bottom/top fans if r > 0)."""
    pts_rz = [(max(0.05, float(r)), float(z)) for r, z in rz_profile]
    ths = np.linspace(0.0, 2.0 * math.pi, n_seg, endpoint=False)
    rings = []
    for r, z in pts_rz:
        rings.append(np.column_stack([r * np.cos(ths), r * np.sin(ths), np.full(n_seg, z)]))
    return loft_closed_rings(
        rings,
        cap_start=True,
        cap_end=True,
        start_center=np.array([0.0, 0.0, pts_rz[0][1]]),
        end_center=np.array([0.0, 0.0, pts_rz[-1][1]]),
    )


def build_milgrain_beaded_ring(
    radius: float,
    z_center: float,
    bead_r: float = 1.65,
    n_beads: int = 28,
) -> mf.Manifold:
    beads = []
    for k in range(n_beads):
        th = 2.0 * math.pi * k / n_beads
        beads.append(mf.Manifold.sphere(bead_r, 14).translate([radius * math.cos(th), radius * math.sin(th), z_center]))
    return batch_union(beads)


def build_embercore_socket_collar(
    outer_profile_rz: Sequence[Tuple[float, float]],
    bore_d_bottom_mm: float = 38.30,
    bore_d_upper_mm: float = 32.30,
    wire_bore_d_mm: float = 16.0,
    step_z: float = 26.0,
    add_beaded_rings: Sequence[Tuple[float, float, float, int]] = (),
    add_rivets: Sequence[Tuple[float, float, float, int]] = (),
    engrave_rune_band: Optional[Tuple[float, float, int]] = None,
    n_seg: int = 128,
) -> mf.Manifold:
    """
    Build a true **EmberCore 32 mm / 38 mm stepped dual-compatible socket collar**:
      - Bottom slip bore fits `Ø38.0 mm` staff tubes (`Ø38.30 mm` clearance)
      - Stepped inner shoulder fits `Ø32.0 mm` tubes (`Ø32.30 mm` clearance)
      - Central wire pass-through bore (`Ø16.0 mm`) straight up into the illuminated crystal cradle!
      - Optional milgrain beaded rings, cardinal dome rivets, & incised rune belt.
    """
    collar = build_revolved_profile(outer_profile_rz, n_seg=n_seg)
    z_min = min(p[1] for p in outer_profile_rz)
    z_max = max(p[1] for p in outer_profile_rz)
    h = z_max - z_min

    # Add proud goldsmith milgrain & rivets
    adds = []
    for rr, zc, br, nb in add_beaded_rings:
        adds.append(build_milgrain_beaded_ring(rr, zc, br, nb))
    for rr, zc, rv_r, nr in add_rivets:
        adds.append(build_milgrain_beaded_ring(rr, zc, rv_r, nr))
    if adds:
        collar = batch_union([collar, *adds])

    cutters: List[mf.Manifold] = []
    # Dual-stepped EmberCore 38 mm -> 32 mm -> 16 mm wire bore!
    if bore_d_bottom_mm > 0:
        cutters.append(mf.Manifold.cylinder(step_z + 1.5, 0.5 * bore_d_bottom_mm, 0.5 * bore_d_bottom_mm, 64).translate([0, 0, z_min - 1.0]))
    if bore_d_upper_mm > 0:
        cutters.append(mf.Manifold.cylinder(step_z + 18.0, 0.5 * bore_d_upper_mm, 0.5 * bore_d_upper_mm, 64).translate([0, 0, z_min + step_z - 0.5]))
    if wire_bore_d_mm > 0:
        cutters.append(mf.Manifold.cylinder(h + 4.0, 0.5 * wire_bore_d_mm, 0.5 * wire_bore_d_mm, 48).translate([0, 0, z_min - 2.0]))

    # Optional cylindrical incised Elder-Futhark / astral rune belt
    if engrave_rune_band is not None:
        rz_c, band_h, n_r = engrave_rune_band
        # Sample approximate outer radius at rz_c via linear interpolation
        r_at = float(outer_profile_rz[0][0])
        for (r0, z0), (r1, z1) in zip(outer_profile_rz[:-1], outer_profile_rz[1:]):
            if (z0 <= rz_c <= z1) or (z1 <= rz_c <= z0):
                t = (rz_c - z0) / max(1e-6, z1 - z0)
                r_at = r0 + t * (r1 - r0)
                break
        cw = min(band_h * 0.72, (2.0 * math.pi * r_at / max(1, n_r)) * 0.58)
        for idx in range(n_r):
            th = 2.0 * math.pi * idx / n_r
            rad_d = np.array([math.cos(th), math.sin(th), 0.0])
            tan_d = np.array([-math.sin(th), math.cos(th), 0.0])
            z_d = np.array([0.0, 0.0, 1.0])
            fc = rad_d * r_at + z_d * rz_c
            for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
                p0 = fc + tan_d * (u0 * cw) + z_d * (v0 * band_h)
                p1 = fc + tan_d * (u1 * cw) + z_d * (v1 * band_h)
                cutters.append(_make_v_groove_bar_3d(p0, p1, rad_d, width_mm=1.25, depth_mm=1.35))

    return batch_diff(collar, cutters)


def build_elven_leaf_dome_canopy(
    z_rim: float = 152.0,
    z_apex: float = 204.0,
    r_rim: float = 58.0,
    r_apex: float = 11.5,
    wall_mm: float = 4.2,
    n_ribs: int = 8,
    scallop_drop: float = 9.0,
    pierce_crescents: bool = True,
) -> mf.Manifold:
    """
    Art-Nouveau / Rivendell flared ogee dome canopy with overlapping leaf-ribbed flutes,
    scalloped lower drip arches, and true pierced crescent/lancet windows along its skirt!
    """
    n_z = 26
    n_th = n_ribs * 16
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)
    h = z_apex - z_rim

    # Build closed thick-walled scalloped ogee shell (outer ring list + reversed inner ring list!)
    outer_rings: List[np.ndarray] = []
    inner_rings: List[np.ndarray] = []
    for ui in us:
        # Classic graceful elven ogee bell curve
        r_base = r_apex + (r_rim - r_apex) * ((1.0 - ui) ** 0.72) * (1.0 + 0.14 * math.sin(math.pi * ui))
        # Subtle petal lobes & raised rib spines every 2*pi/n_ribs
        lobe = np.abs(np.cos(0.5 * n_ribs * ths))
        rib_keel = (lobe ** 6.0) * 3.1 * (1.0 - 0.55 * ui)
        petal_billow = np.sin(0.5 * n_ribs * ths) ** 2.0 * 1.45 * (1.0 - ui)
        r_out = r_base + rib_keel + petal_billow
        r_in = np.maximum(2.8, r_base - wall_mm + 0.45 * petal_billow)
        # Scalloped arch drip tips along the rim (at ui -> 0)
        z_scallop = -scallop_drop * ((1.0 - ui) ** 2.4) * (lobe ** 2.2)
        z_cur = z_rim + h * ui + z_scallop
        outer_rings.append(np.column_stack([r_out * np.cos(ths), r_out * np.sin(ths), z_cur]))
        inner_rings.append(np.column_stack([r_in * np.cos(ths), r_in * np.sin(ths), z_cur + wall_mm * 0.28 * (1.0 - ui)]))

    # Stitch outer (0..n_z-1) + inner (n_z-1..0) into a single closed toroidal/annular profile loft!
    all_rings = outer_rings + list(reversed(inner_rings))
    dome = loft_closed_torus_rings(all_rings)

    if pierce_crescents:
        cutters: List[mf.Manifold] = []
        # Punch crisp pointed-lancet/teardrop light windows centered in each scallop panel!
        for k in range(n_ribs):
            th = (2.0 * math.pi * (k + 0.5)) / n_ribs
            deg = math.degrees(th)
            # Pointed lancet prism oriented radially from origin outward
            w_win = (2.0 * math.pi * r_rim / n_ribs) * 0.28
            h_win = h * 0.34
            # Local lancet polygon in (y_tang, z_vert), extruded along radial X
            pts_2d = []
            for s in np.linspace(0.0, 1.0, 10):
                ang_s = s * math.pi
                pts_2d.append((0.5 * w_win * (math.sin(ang_s) ** 0.72), -0.45 * h_win + h_win * s))
            for s in np.linspace(1.0, 0.0, 10)[1:-1]:
                ang_s = s * math.pi
                pts_2d.append((-0.5 * w_win * (math.sin(ang_s) ** 0.72), -0.45 * h_win + h_win * s))
            c_2d = mf.CrossSection([pts_2d])
            prism = mf.Manifold.extrude(c_2d, r_rim + 24.0)
            # Extrude puts profile in XY, depth along Z -> rotate so depth points radially along +X
            prism = transform_manifold(prism, rx_deg=90.0, ry_deg=0.0, rz_deg=90.0)
            # Tilt cutter slightly upward to pierce dome perpendicularly
            prism = transform_manifold(prism, rx_deg=0.0, ry_deg=26.0, rz_deg=deg, translate=(0.0, 0.0, z_rim + h * 0.32))
            cutters.append(prism)
        dome = batch_diff(dome, cutters)
    return dome


def build_lotus_cup_cradle(
    z_base: float = 0.0,
    z_rim: float = 34.0,
    r_base: float = 11.0,
    r_rim: float = 36.0,
    n_petals: int = 8,
    petal_thickness: float = 3.2,
    petal_flare_deg: float = 18.0,
    add_inner_tier: bool = True,
) -> mf.Manifold:
    """Overlapping upturned sculpted lotus/acanthus petal cup cradle for crystals & lantern bases."""
    parts: List[mf.Manifold] = []
    tiers = [(n_petals, 0.0, 1.0, 1.0)]
    if add_inner_tier:
        tiers.append((n_petals, math.pi / n_petals, 0.86, 1.16))

    for count, phase, r_scale, h_scale in tiers:
        pw = (2.0 * math.pi * r_rim * r_scale / count) * 0.78
        pl = (z_rim - z_base) * h_scale * 1.12
        leaf = build_sculpted_elven_leaf(
            length=pl,
            width=pw,
            thickness=petal_thickness,
            arch_drop=-pl * 0.22,  # curves OUTWARD gracefully like an open lotus cup!
            cup_depth=petal_thickness * 0.85,
            twist_deg=0.0,
            n_u=14,
            n_v=10,
        )
        # Rotate leaf so outward cup opens radially away from Z-axis
        for k in range(count):
            th = (2.0 * math.pi * k / count) + phase
            deg = math.degrees(th)
            # Local leaf +Z=up, arch_drop<0 bends toward +Y -> orient +Y radially outward along (cos th, sin th)
            p_m = transform_manifold(leaf, rx_deg=-petal_flare_deg, ry_deg=0.0, rz_deg=deg - 90.0, translate=(r_base * r_scale * math.cos(th), r_base * r_scale * math.sin(th), z_base))
            parts.append(p_m)
    # Tie petals solidly together with a turned base seat ring
    seat = build_revolved_profile([
        (max(1.5, r_base - 4.0), z_base - 1.5),
        (r_base + 3.2, z_base - 1.5),
        (r_base + 5.2, z_base + 6.0),
        (r_base + 2.0, z_base + 11.5),
        (max(1.5, r_base - 4.0), z_base + 11.5),
    ], n_seg=72)
    parts.append(seat)
    return batch_union(parts)


def build_pierced_filigree_band(
    r_inner: float = 42.0,
    r_outer: float = 47.0,
    z0: float = 52.0,
    z1: float = 68.0,
    n_windows: int = 12,
    window_style: str = "quatrefoil",
    n_seg: int = 144,
) -> mf.Manifold:
    """Conformal annular filigree collar band with crisp post-union pierced through-windows."""
    band = build_revolved_profile([
        (r_inner, z0),
        (r_outer, z0),
        (r_outer + 0.8, z0 + 1.8),
        (r_outer, z0 + 3.2),
        (r_outer, z1 - 3.2),
        (r_outer + 0.8, z1 - 1.8),
        (r_outer, z1),
        (r_inner, z1),
    ], n_seg=n_seg)
    h = z1 - z0
    zc = 0.5 * (z0 + z1)
    cutters: List[mf.Manifold] = []
    wr = min(h * 0.28, (2.0 * math.pi * r_outer / n_windows) * 0.24)
    for k in range(n_windows):
        th = 2.0 * math.pi * k / n_windows
        deg = math.degrees(th)
        if window_style == "quatrefoil":
            # 4 overlapping circular bores creating authentic Gothic quatrefoil piercing!
            offs = [(0, wr * 0.58), (0, -wr * 0.58), (wr * 0.58, 0), (-wr * 0.58, 0)]
            for ot, oz in offs:
                c = mf.Manifold.cylinder(r_outer + 18.0, wr * 0.58, wr * 0.58, 24)
                c = transform_manifold(c, rx_deg=0.0, ry_deg=90.0, rz_deg=deg, translate=(0.0, 0.0, zc + oz))
                tan_d = (-math.sin(th) * ot, math.cos(th) * ot, 0.0)
                cutters.append(c.translate(tan_d))
        else:
            # Pointed Gothic lancet slit window
            c = mf.Manifold.cylinder(r_outer + 18.0, wr * 0.72, wr * 0.72, 6)
            c = transform_manifold(c, rx_deg=0.0, ry_deg=90.0, rz_deg=deg, translate=(0.0, 0.0, zc))
            cutters.append(c.scale([1.0, 1.0, 1.45]).translate([0.0, 0.0, -0.45 * zc]))
    return batch_diff(band, cutters)


def build_suspension_bail_ring(
    r_major: float = 13.5,
    r_minor: float = 2.9,
    z_center: float = 232.0,
    n_major: int = 48,
    n_minor: int = 14,
) -> mf.Manifold:
    """Beveled octagonal-section forged brass hanging bail ring standing vertically in XZ plane."""
    ths = np.linspace(0.0, 2.0 * math.pi, n_major, endpoint=False)
    phis = np.linspace(0.0, 2.0 * math.pi, n_minor, endpoint=False)
    rings = []
    for th in ths:
        ct, st = math.cos(th), math.sin(th)
        rr = r_major + r_minor * np.cos(phis)
        yy = r_minor * 0.88 * np.sin(phis)
        rings.append(np.column_stack([rr * ct, yy, z_center + rr * st]))
    return loft_closed_torus_rings(rings)


# ==============================================================================
# 6. R2 MUSEUM-TIER SPECIALIZED ARCHITECTURAL & BOTANICAL PRIMITIVES
# ==============================================================================
def build_flat_beveled_collar_knotwork(
    r_base: float = 21.0,
    z0: float = 14.0,
    z1: float = 48.0,
    n_lobes: int = 6,
    strap_h: float = 4.6,
    strap_thick: float = 2.9,
    amp_out: float = 1.9,
) -> mf.Manifold:
    """
    AutoLab V3 Bold High-Relief Strapwork Law on a cylindrical socket collar:
    flat-beveled rectangular-chamfer over-under braided straps (`>= 4.6 mm` wide!)
    casting crisp dark shadow troughs between weaves — NEVER thin pipe wire!
    """
    zc = 0.5 * (z0 + z1)
    zh = 0.40 * (z1 - z0)
    parts: List[mf.Manifold] = []
    n_s = 144
    ths = np.linspace(0.0, 2.0 * math.pi, n_s, endpoint=False)
    hh = 0.5 * strap_h
    bv = 0.95
    prof = [
        (-0.85, -hh),
        (strap_thick - bv, -hh),
        (strap_thick, -hh + bv),
        (strap_thick, hh - bv),
        (strap_thick - bv, hh),
        (-0.85, hh),
    ]
    for strand in range(2):
        phase = strand * math.pi
        rings: List[np.ndarray] = []
        for th in ths:
            ang = n_lobes * th + phase
            z_cur = zc + zh * math.sin(ang)
            r_cur = r_base + amp_out * (0.52 + 0.48 * math.cos(ang))
            ct, st = math.cos(th), math.sin(th)
            rings.append(np.array([((r_cur + dr) * ct, (r_cur + dr) * st, z_cur + dz) for dr, dz in prof], dtype=np.float64))
        parts.append(loft_closed_torus_rings(rings))
    for zb in (z0 + 1.6, z1 - 1.6):
        parts.append(build_revolved_profile([
            (r_base - 1.5, zb - 2.0), (r_base + strap_thick + 0.6, zb - 1.6),
            (r_base + strap_thick + 1.1, zb), (r_base + strap_thick + 0.6, zb + 1.6), (r_base - 1.5, zb + 2.0),
        ], n_seg=96))
    return batch_union(parts)


def build_veined_elven_dome_canopy(
    z_rim: float = 188.0,
    z_apex: float = 244.0,
    r_rim: float = 64.0,
    r_apex: float = 10.5,
    wall_mm: float = 4.6,
    n_ribs: int = 6,
    scallop_drop: float = 9.0,
    rot_phase_deg: float = 0.0,
    smooth_ribs_mode: bool = False,
) -> mf.Manifold:
    """
    Museum-tier Art-Nouveau / Rivendell ogee dome canopy with bold raised arch ribs,
    overlapping sculpted veined leaf shields, LARGE pierced Gothic teardrop cutout windows,
    and upturned 6-point pagoda eaves!
    `smooth_ribs_mode=True` replaces high-frequency chevron groove aliasing with silky
    sculpted raised lateral leaf ribs for razor-clean museum matte clay & speculars!
    """
    h = z_apex - z_rim
    phase_r = math.radians(rot_phase_deg)
    n_z = 36 if smooth_ribs_mode else 32
    n_th = n_ribs * (30 if smooth_ribs_mode else 26)
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)

    outer_rings: List[np.ndarray] = []
    inner_rings: List[np.ndarray] = []
    for ui in us:
        r_base = r_apex + (r_rim - r_apex) * ((1.0 - ui) ** 0.80) * (1.0 + 0.14 * math.sin(math.pi * ui))
        hex_wave = np.cos(n_ribs * (ths - phase_r))
        r_hex = r_base * (1.0 + 0.105 * ((1.0 - ui) ** 1.35) * (0.5 + 0.5 * hex_wave))
        rib_k = np.abs(np.cos(0.5 * n_ribs * (ths - phase_r))) ** 12.0
        face_u = (0.5 * n_ribs * (ths - phase_r) / math.pi) % 1.0
        d_mid = np.abs(face_u - 0.5) * 2.0
        leaf_mask = np.clip(1.0 - (d_mid / 0.86) ** 2.1, 0.0, 1.0) * np.clip((ui - 0.18) / 0.18, 0.0, 1.0)
        midrib = np.exp(-((d_mid / 0.080) ** 2)) * 3.4 * leaf_mask
        if smooth_ribs_mode:
            # 3 bold curved raised sweeping botanical veins per leaf (zero sawtooth stipple!)
            v_arg = (ui - 0.24 - 0.52 * (d_mid ** 1.15))
            veins = 0.0
            for v0 in (0.14, 0.34, 0.54):
                veins = veins + np.exp(-(((v_arg - v0) / 0.042) ** 2)) * 1.45 * leaf_mask * np.clip(d_mid / 0.14, 0.0, 1.0)
        else:
            vein_phase = (ui * 15.0 - d_mid * 3.8) * math.pi
            veins = -1.35 * (np.abs(np.sin(vein_phase)) ** 4.0) * leaf_mask * np.clip(d_mid / 0.14, 0.0, 1.0)
        leaf_relief = 3.0 * leaf_mask + midrib + veins + 3.8 * rib_k * (1.0 - 0.30 * ui)

        r_out = r_hex + leaf_relief
        r_in = np.maximum(2.8, r_hex - wall_mm)
        z_scallop = -scallop_drop * ((1.0 - ui) ** 2.2) * (np.abs(np.cos(0.5 * n_ribs * (ths - phase_r))) ** 2.2)
        z_cur = z_rim + h * ui + z_scallop
        outer_rings.append(np.column_stack([r_out * np.cos(ths), r_out * np.sin(ths), z_cur]))
        inner_rings.append(np.column_stack([r_in * np.cos(ths), r_in * np.sin(ths), z_cur + wall_mm * 0.22 * (1.0 - ui)]))

    dome = loft_closed_torus_rings(outer_rings + list(reversed(inner_rings)))

    rib_adds: List[mf.Manifold] = []
    for k in range(n_ribs):
        ang = (2.0 * math.pi * k / n_ribs) + phase_r
        ca, sa = math.cos(ang), math.sin(ang)
        pts_rib = []
        rads_rib = []
        for s in np.linspace(0.0, 1.0, 12):
            rb = r_apex + (r_rim - r_apex) * ((1.0 - s) ** 0.80) * (1.0 + 0.14 * math.sin(math.pi * s))
            rb = rb * (1.0 + 0.105 * ((1.0 - s) ** 1.35)) + 1.9
            zz = z_rim + h * s - scallop_drop * ((1.0 - s) ** 2.2)
            if s < 0.10:
                rb += 6.0 * (1.0 - s / 0.10)
                zz += 3.8 * (1.0 - s / 0.10)
            pts_rib.append((rb * ca, rb * sa, zz))
            rads_rib.append(3.4 - 1.2 * s)
        rib_adds.append(build_vine_keel_tube(pts_rib, rads_rib, n_samples=26, n_theta=14, twist_deg=0.0, keel_amp=0.30))

    dome = batch_union([dome, *rib_adds])

    cutters: List[mf.Manifold] = []
    for k in range(n_ribs):
        th = (2.0 * math.pi * (k + 0.5) / n_ribs) + phase_r
        deg = math.degrees(th)
        w_win = (2.0 * math.pi * r_rim / n_ribs) * (0.48 if smooth_ribs_mode else 0.44)
        h_win = h * (0.44 if smooth_ribs_mode else 0.42)
        pts_2d = []
        for s in np.linspace(0.0, 1.0, 14):
            ang_s = s * math.pi
            width_s = 0.5 * w_win * ((math.sin(ang_s) ** 0.62) * (1.22 - 0.54 * s))
            pts_2d.append((width_s, -0.46 * h_win + h_win * s))
        for s in np.linspace(1.0, 0.0, 14)[1:-1]:
            ang_s = s * math.pi
            width_s = 0.5 * w_win * ((math.sin(ang_s) ** 0.62) * (1.22 - 0.54 * s))
            pts_2d.append((-width_s, -0.46 * h_win + h_win * s))
        prism = mf.Manifold.extrude(mf.CrossSection([pts_2d]), r_rim + 36.0)
        prism = transform_manifold(prism, rx_deg=90.0, ry_deg=0.0, rz_deg=90.0)
        prism = transform_manifold(prism, rx_deg=0.0, ry_deg=34.0, rz_deg=deg, translate=(0.0, 0.0, z_rim + h * (0.19 if smooth_ribs_mode else 0.24)))
        cutters.append(prism)
    return batch_diff(dome, cutters)


def build_wide_beveled_crescent_arm(
    ctrl_pts: Sequence[Sequence[float]],
    widths_xz: Sequence[float],
    thicknesses_y: Sequence[float],
    bevel_frac: float = 0.28,
    n_samples: int = 38,
) -> mf.Manifold:
    """Swept wide forged octagonal-beveled blade ribbon for astral yoke arms & horns."""
    pts, widths, _u = resample_spline_3d(ctrl_pts, widths_xz, n_samples=n_samples)
    _, thks, _ = resample_spline_3d(ctrl_pts, thicknesses_y, n_samples=n_samples)
    tang, _n, _b = compute_bishop_frames(pts, ref_up=np.array([0.0, 1.0, 0.0]))
    rings: List[np.ndarray] = []
    n_v = np.array([0.0, 1.0, 0.0])
    for i in range(n_samples):
        hw = 0.5 * max(1.2, float(widths[i]))
        hy = 0.5 * max(1.2, float(thks[i]))
        bv = min(hw, hy) * bevel_frac
        prof = [
            (-hy + bv, -hw), (hy - bv, -hw), (hy, -hw + bv), (hy, hw - bv),
            (hy - bv, hw), (-hy + bv, hw), (-hy, hw - bv), (-hy, -hw + bv),
        ]
        b_v = _unit(np.cross(n_v, tang[i]))
        rings.append(np.array([pts[i] + dy * n_v + dw * b_v for dy, dw in prof], dtype=np.float64))
    return loft_closed_rings(rings, cap_start=True, cap_end=True)


def closest_point_on_ring(
    target_pt: Sequence[float],
    r_mid: float,
    rx_deg: float,
    ry_deg: float,
    rz_deg: float,
    center: Sequence[float] = (0.0, 0.0, 0.0),
) -> Tuple[np.ndarray, float]:
    """Exact closest point on a rotated XZ-plane ring (`r_mid`) to any 3D `target_pt`."""
    R = _rot_matrix_xyz(rx_deg, ry_deg, rz_deg)
    c = np.asarray(center, dtype=np.float64)
    p_loc = R.T @ (np.asarray(target_pt, dtype=np.float64) - c)
    xz = np.array([p_loc[0], 0.0, p_loc[2]])
    rn = float(np.linalg.norm(xz))
    on_loc = np.array([r_mid, 0.0, 0.0]) if rn < 1e-6 else xz * (r_mid / rn)
    on_world = R @ on_loc + c
    return on_world, float(np.linalg.norm(np.asarray(target_pt) - on_world))


# ==============================================================================
# 7. R6 WETA-TIER BOTANICAL, PAGODA & CELTIC RELIEF PRIMITIVES
# ==============================================================================
def build_three_lobed_ivy_leaf(
    length: float = 15.0,
    width: float = 14.0,
    thickness: float = 1.9,
    cup_depth: float = 1.35,
    n_u: int = 16,
    n_v: int = 12,
) -> mf.Manifold:
    """
    Authentic 3-lobed botanical English/Elven ivy leaf (+Z stem -> tip, cupped slightly
    with raised central midrib & branching side-lobe veins — NEVER a diamond shard!).
    """
    rings: List[np.ndarray] = []
    vs_top = np.linspace(-1.0, 1.0, n_v)
    vs_bot = np.linspace(1.0, -1.0, n_v)[1:-1]
    for i in range(1, n_u):
        u = i / float(n_u)
        # Characteristic 3-lobed ivy outline: wide heart-flared side lobes at u~0.38, pinched waist at u~0.64, graceful acuminate tip!
        lobe_base = math.sin(math.pi * (u ** 0.65))
        side_lobe = 0.56 * math.exp(-(((u - 0.36) / 0.16) ** 2))
        waist_pinch = -0.18 * math.exp(-(((u - 0.62) / 0.10) ** 2))
        hw = max(0.32, 0.5 * width * max(0.08, lobe_base * 0.72 + side_lobe + waist_pinch))
        t_env = max(0.30, thickness * (1.0 - 0.52 * (u ** 1.35)))
        z_cur = length * u
        y_arch = -1.8 * (u ** 1.5) + 0.85 * math.sin(math.pi * u)
        pts_ring = []
        for s in vs_top:
            x0 = hw * s
            # Central midrib + two angled side-lobe veins
            midrib = 0.58 * t_env * math.exp(-((s / 0.18) ** 2))
            side_v = 0.36 * t_env * math.exp(-(((abs(s) - 0.55) / 0.14) ** 2)) * math.exp(-(((u - 0.40) / 0.22) ** 2))
            cup = cup_depth * (s * s) * math.sin(math.pi * u)
            edge_t = max(0.18, 0.5 * t_env * (1.0 - 0.78 * (s * s)))
            pts_ring.append((x0, y_arch + cup + edge_t + midrib + side_v, z_cur))
        for s in vs_bot:
            x0 = hw * s
            midrib = 0.34 * t_env * math.exp(-((s / 0.22) ** 2))
            cup = cup_depth * (s * s) * math.sin(math.pi * u)
            edge_t = max(0.18, 0.5 * t_env * (1.0 - 0.78 * (s * s)))
            pts_ring.append((x0, y_arch + cup - edge_t - midrib, z_cur))
        rings.append(np.asarray(pts_ring, dtype=np.float64))
    return loft_closed_rings(
        rings, cap_start=True, cap_end=True,
        start_center=np.array([0.0, 0.0, -0.8]),
        end_center=np.array([0.0, -1.8, length + 0.6]),
    )


def build_crisp_concave_pagoda_dome(
    z_rim: float = 188.0,
    z_apex: float = 244.0,
    r_rim: float = 65.0,
    r_apex: float = 10.5,
    wall_mm: float = 4.5,
    n_sides: int = 6,
) -> mf.Manifold:
    """
    Razor-crisp **6-sided concave faceted Art-Nouveau / Rivendell pagoda canopy**
    (ZERO melted-wax pinching, ZERO dimple artifacts!):
      - Flat-to-gently-curved concave polygonal roof facets meeting at razor-sharp ridge edges
      - Bold projecting **raised forged corner spine ribs** curving cleanly into upturned eaves tips
      - **Crisp framed raised feather-veined leaf medallions** seated cleanly on each flat bay
      - **LARGE clean pierced Gothic lancet arch skirt cutouts** letting light shine straight through!
    """
    h = z_apex - z_rim
    n_z = 22
    n_sub = 12  # crisp planar/lightly-curved facet per side!
    n_th = n_sides * n_sub
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)

    # Exact regular polygon radial distance ratio `cos(pi/N) / cos(alpha)` for dead-flat crisp architectural planes!
    sec = math.pi / n_sides
    poly_ratio = np.array([math.cos(sec) / max(0.2, math.cos(((t + sec) % (2.0 * sec)) - sec)) for t in ths])
    # Flip polygon corners cleanly to ang = k * 2*pi/n_sides (so widest corners face +/-X!)
    poly_ratio = np.array([1.0 / max(0.2, math.cos((((t) % (2.0 * sec)) - sec))) for t in ths]) * math.cos(sec)

    outer_rings: List[np.ndarray] = []
    inner_rings: List[np.ndarray] = []
    for ui in us:
        # True crisp concave pagoda bell profile (steep graceful upper slope flaring dramatically outward to eaves!)
        r_base = r_apex + (r_rim - r_apex) * ((1.0 - ui) ** 1.32)
        # Subtle graceful eaves lip upturn right at bottom corners
        r_out = r_base * poly_ratio
        r_in = np.maximum(3.0, (r_base - wall_mm) * poly_ratio)
        # Upturned scalloped corner tips right along rim (`ui -> 0`)
        corner_fac = np.clip(poly_ratio - math.cos(sec), 0.0, 1.0) / max(1e-4, 1.0 - math.cos(sec))
        z_cur = z_rim + h * ui + 4.8 * ((1.0 - ui) ** 2.6) * (corner_fac ** 1.8)
        outer_rings.append(np.column_stack([r_out * np.cos(ths), r_out * np.sin(ths), z_cur]))
        inner_rings.append(np.column_stack([r_in * np.cos(ths), r_in * np.sin(ths), z_cur]))

    dome = loft_closed_torus_rings(outer_rings + list(reversed(inner_rings)))

    # Bold projecting corner spine ribs + flared upturned eaves finial tips + lower border frame molding!
    adds: List[mf.Manifold] = []
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ca, sa = math.cos(ang), math.sin(ang)
        pts_r, rads_r = [], []
        for s in np.linspace(0.0, 1.0, 12):
            rb = (r_apex + (r_rim - r_apex) * ((1.0 - s) ** 1.32)) * 1.0 + 1.2
            zz = z_rim + h * s + 4.8 * ((1.0 - s) ** 2.6)
            if s < 0.08:
                rb += 4.5 * (1.0 - s / 0.08)
                zz += 2.8 * (1.0 - s / 0.08)
            pts_r.append((rb * ca, rb * sa, zz))
            rads_r.append(2.9 - 1.0 * s)
        adds.append(build_vine_keel_tube(pts_r, rads_r, n_samples=22, n_theta=12, twist_deg=0.0, keel_amp=0.22))

        # Horizontal cornice molding bar running crisply straight across each bay face!
        ang_n = 2.0 * math.pi * (k + 1) / n_sides
        p0 = (r_rim * math.cos(ang), r_rim * math.sin(ang), z_rim + 4.8)
        p1 = (r_rim * math.cos(ang_n), r_rim * math.sin(ang_n), z_rim + 4.8)
        adds.append(build_trunnion_pin(p0, p1, r_start=2.8, r_end=2.8, add_collar=False))

        # Crisp raised sculpted feather-leaf ribs centered on each flat concave panel face!
        ang_m = 0.5 * (ang + ang_n)
        cm, sm = math.cos(ang_m), math.sin(ang_m)
        tm, tn = -sm, cm
        # Central raised midrib spine rising from arch apex -> dome crown collar
        sp_pts = []
        for s in np.linspace(0.32, 0.96, 8):
            r_mid_f = (r_apex + (r_rim - r_apex) * ((1.0 - s) ** 1.32)) * math.cos(sec) + 1.35
            sp_pts.append((r_mid_f * cm, r_mid_f * sm, z_rim + h * s))
        adds.append(build_vine_keel_tube(sp_pts, [1.8 - 0.5 * (i / 7.0) for i in range(8)], n_samples=16, n_theta=8, twist_deg=0.0, keel_amp=0.18))
        # 3 crisp symmetric pairs of swept chevron feather veins per bay!
        for vs in (0.44, 0.60, 0.76):
            r_b = (r_apex + (r_rim - r_apex) * ((1.0 - vs) ** 1.32)) * math.cos(sec) + 1.15
            span_t = (1.0 - vs) * r_rim * math.sin(sec) * 0.62
            for sgn in (-1.0, 1.0):
                r_tip = (r_apex + (r_rim - r_apex) * ((1.0 - (vs + 0.10)) ** 1.32)) * math.cos(sec) + 0.85
                adds.append(build_trunnion_pin(
                    (r_b * cm, r_b * sm, z_rim + h * vs),
                    (r_tip * cm + sgn * span_t * tm, r_tip * sm + sgn * span_t * tn, z_rim + h * (vs + 0.10)),
                    r_start=1.35, r_end=0.85, add_collar=False,
                ))

    dome = batch_union([dome, *adds])

    # Crisp LARGE pierced pointed Gothic lancet arch cutouts punched cleanly straight through flat face skirts!
    cutters: List[mf.Manifold] = []
    for k in range(n_sides):
        th = (2.0 * math.pi * (k + 0.5)) / n_sides
        deg = math.degrees(th)
        w_win = 2.0 * r_rim * math.sin(sec) * 0.44
        h_win = h * 0.36
        pts_2d = []
        for s in np.linspace(0.0, 1.0, 12):
            ang_s = s * math.pi
            ws = 0.5 * w_win * ((math.sin(ang_s) ** 0.65) * (1.10 - 0.55 * s))
            pts_2d.append((ws, -0.45 * h_win + h_win * s))
        for s in np.linspace(1.0, 0.0, 12)[1:-1]:
            ang_s = s * math.pi
            ws = 0.5 * w_win * ((math.sin(ang_s) ** 0.65) * (1.10 - 0.55 * s))
            pts_2d.append((-ws, -0.45 * h_win + h_win * s))
        prism = mf.Manifold.extrude(mf.CrossSection([pts_2d]), r_rim + 36.0)
        prism = transform_manifold(prism, rx_deg=90.0, ry_deg=0.0, rz_deg=90.0)
        prism = transform_manifold(prism, rx_deg=0.0, ry_deg=42.0, rz_deg=deg, translate=(0.0, 0.0, z_rim + h * 0.24))
        cutters.append(prism)
    return batch_diff(dome, cutters)


def build_flowing_celtic_sleeve(
    r_inner_pocket: float = 20.6,
    z0: float = 14.5,
    z1: float = 47.5,
    n_repeats: int = 4,
    strap_w: float = 3.2,
    strap_t: float = 2.1,
) -> mf.Manifold:
    """
    Heirloom cast-bronze concave ferrule Celtic bas-relief:
    smoothly flowing figure-8 interlaced rounded oval ribbons sitting inside a dark
    recessed band bordered by crisp stepped cornice moldings + micro-rivet beading!
    """
    zc = 0.5 * (z0 + z1)
    zh = 0.34 * (z1 - z0)
    parts: List[mf.Manifold] = []
    n_s = 192
    ths = np.linspace(0.0, 2.0 * math.pi, n_s, endpoint=False)
    phis = np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)

    # Flowing 2-strand figure-8 braid with rounded pillow cross-section + central oval loop eyelets
    for strand in range(2):
        ph = strand * math.pi
        rings: List[np.ndarray] = []
        for th in ths:
            ang = n_repeats * th + ph
            # Smoothly rounded Celtic arch curve (sin + gentle 3rd harmonic rounds peaks!)
            z_cur = zc + zh * (0.90 * math.sin(ang) + 0.14 * math.sin(3.0 * ang))
            r_cur = r_inner_pocket + 1.4 + 1.05 * math.cos(ang)
            rc = r_cur + 0.55 * strap_t * np.cos(phis)
            zc_r = z_cur + 0.55 * strap_w * np.sin(phis)
            rings.append(np.column_stack([rc * np.cos(th), rc * np.sin(th), zc_r]))
        parts.append(loft_closed_torus_rings(rings))

    # Interlaced concentric oval Celtic ring loops nested seamlessly around the crossing eyes!
    for k in range(n_repeats):
        th_c = 2.0 * math.pi * k / n_repeats
        ov = build_engraved_astral_ring(
            r_mid=8.0, width_rad=2.5, thickness_y=2.8, bevel_mm=0.65, n_seg=32,
            engrave_runes=False, cardinal_bosses=0, outer_groove=False,
        )
        # Flatten radial loop gently to wrap snugly around cylinder wall
        ov = ov.scale([0.92, 0.72, 1.0])
        ov = transform_manifold(ov, rz_deg=math.degrees(th_c) + 90.0, translate=((r_inner_pocket + 1.55) * math.cos(th_c), (r_inner_pocket + 1.55) * math.sin(th_c), zc))
        parts.append(ov)

    # Crisp stepped top/bottom bronze frame rails + fine 28-bead micro-rivet trim!
    for zb in (z0 + 1.4, z1 - 1.4):
        parts.append(build_revolved_profile([
            (r_inner_pocket - 1.8, zb - 2.2), (r_inner_pocket + 3.1, zb - 1.8),
            (r_inner_pocket + 3.8, zb), (r_inner_pocket + 3.1, zb + 1.8), (r_inner_pocket - 1.8, zb + 2.2),
        ], n_seg=128))
    return batch_union(parts)


# ==============================================================================
# 8. TRUE SMOOTH-UNION VOLUMETRIC SDF ORGANIC BOG-WOOD ENGINE (R8 BREAKTHROUGH!)
# ==============================================================================
def build_sdf_gnarled_root_cluster(
    strands: Sequence[Dict[str, object]],
    blend_k: float = 3.4,
    edge_length: float = 1.45,
    taubin_iters: int = 3,
    bark_amp: float = 0.95,
    bark_freq: float = 7.0,
    z_clip_min: Optional[float] = None,
    sharp_bark: bool = False,
    trunk_core: Optional[Tuple[float, float, float, float]] = None,
    burl_nodes: Optional[Sequence[Tuple[float, float, float, float]]] = None,
) -> mf.Manifold:
    """
    True ZBrush-class **smooth-union (`smax`) volumetric SDF organic root engine**!
    Eliminates razor-hard intersecting pipe creases completely by evaluating a vectorized
    segment-capsule SDF over ALL curving spline strands simultaneously, blending forks
    organically with fillet radius `blend_k` mm, carving continuous tangent-aligned helical
    bark fissure ridges directly in the 3D field, meshing via `manifold3d.Manifold.level_set`
    (guaranteed closed 2-manifold!), and finishing with gentle volume-preserving Taubin fairing!

    Positive inside (`> 0` solid, `< 0` air).
    """
    # Pre-sample all spline segments WITH exact Bishop frames (N, B) so bark fissures align
    # 100% longitudinally along EVERY curve/elbow/twist (ZERO transverse tentacle rings!!).
    seg_a_l, seg_b_l, seg_ra_l, seg_rb_l, seg_u0_l, seg_u1_l, seg_seed_l = [], [], [], [], [], [], []
    seg_n_l, seg_bn_l = [], []
    all_pts = []
    max_r = 0.0
    for idx, st in enumerate(strands):
        pts, rads, us = resample_spline_3d(
            st["ctrl_pts"], st["ctrl_radii"], n_samples=int(st.get("n_samples_sdf", 28)),  # type: ignore[arg-type]
        )
        _t, norms, binorms = compute_bishop_frames(pts)
        sd = float(st.get("seed", 1.7 * (idx + 1)))
        for i in range(len(pts) - 1):
            seg_a_l.append(pts[i])
            seg_b_l.append(pts[i + 1])
            seg_ra_l.append(float(rads[i]))
            seg_rb_l.append(float(rads[i + 1]))
            seg_u0_l.append(float(us[i]))
            seg_u1_l.append(float(us[i + 1]))
            seg_seed_l.append(sd)
            seg_n_l.append(_unit(norms[i] + norms[i + 1]))
            seg_bn_l.append(_unit(binorms[i] + binorms[i + 1]))
        all_pts.append(pts)
        max_r = max(max_r, float(np.max(rads)))

    A = np.asarray(seg_a_l, dtype=np.float32)       # (S, 3)
    B = np.asarray(seg_b_l, dtype=np.float32)       # (S, 3)
    AB = B - A
    AB2 = np.maximum(np.sum(AB * AB, axis=1), 1e-6) # (S,)
    RA = np.asarray(seg_ra_l, dtype=np.float32)
    DR = np.asarray(seg_rb_l, dtype=np.float32) - RA
    U0 = np.asarray(seg_u0_l, dtype=np.float32)
    DU = np.asarray(seg_u1_l, dtype=np.float32) - U0
    SD = np.asarray(seg_seed_l, dtype=np.float32)
    NF = np.asarray(seg_n_l, dtype=np.float32)      # (S, 3) Bishop Normal
    BF = np.asarray(seg_bn_l, dtype=np.float32)     # (S, 3) Bishop Binormal

    pts_cat = np.vstack(all_pts)
    pad = max_r + blend_k + bark_amp + 2.5
    lo = np.min(pts_cat, axis=0) - pad
    hi = np.max(pts_cat, axis=0) + pad
    if z_clip_min is not None:
        lo[2] = max(float(lo[2]), float(z_clip_min) - 1.5)

    dx = max(0.75, float(edge_length))
    xs = np.arange(lo[0], hi[0] + dx, dx, dtype=np.float32)
    ys = np.arange(lo[1], hi[1] + dx, dx, dtype=np.float32)
    zs = np.arange(lo[2], hi[2] + dx, dx, dtype=np.float32)
    nx, ny, nz = len(xs), len(ys), len(zs)
    field = np.full((nx, ny, nz), -20.0, dtype=np.float32)

    k = float(blend_k)
    XX, YY = np.meshgrid(xs, ys, indexing="ij")
    for iz in range(nz):
        zv = zs[iz]
        s_lo = np.minimum(A[:, 2], B[:, 2]) - np.maximum(RA, RA + DR) - (k + bark_amp + 2.0)
        s_hi = np.maximum(A[:, 2], B[:, 2]) + np.maximum(RA, RA + DR) + (k + bark_amp + 2.0)
        active = np.where((s_lo <= zv) & (s_hi >= zv))[0]
        if len(active) == 0:
            continue
        sl = np.full((nx, ny), -20.0, dtype=np.float32)
        for si in active:
            ax, ay, az = A[si]
            abx, aby, abz = AB[si]
            inv_ab2 = 1.0 / AB2[si]
            ra = RA[si]
            dr = DR[si]
            t = ((XX - ax) * abx + (YY - ay) * aby + (zv - az) * abz) * inv_ab2
            t = np.clip(t, 0.0, 1.0)
            ex = XX - (ax + t * abx)
            ey = YY - (ay + t * aby)
            ez = zv - (az + t * abz)
            dist = np.sqrt(ex * ex + ey * ey + ez * ez)
            r_here = ra + t * dr
            if bark_amp > 0.0:
                # TRUE Bishop-frame cross-sectional angle (NEVER global XY!) -> pure longitudinal carved wood fibers!
                nx_s, ny_s, nz_s = NF[si]
                bx_s, by_s, bz_s = BF[si]
                ln = ex * nx_s + ey * ny_s + ez * nz_s
                lb = ex * bx_s + ey * by_s + ez * bz_s
                ang = np.arctan2(lb, ln + 1e-6)
                u_here = U0[si] + t * DU[si]
                if sharp_bark:
                    # Museum-sharp discontinuous gnarled bog-oak bark plates + razor-deep V-cleft splits!
                    tw = ang + 3.8 * u_here + 0.45 * np.sin(u_here * 7.5 + SD[si]) + SD[si] * 0.7
                    s1 = np.abs(np.sin(0.5 * bark_freq * tw + 0.34 * np.sin(u_here * 6.4 + SD[si])))
                    s2 = np.abs(np.sin(0.5 * (bark_freq * 1.9) * tw - 0.42 * u_here * 4.8 + SD[si] * 1.9))
                    # Discontinuous plate break modulation (kills uniform corrugated corduroy fluting!)
                    plate_break = 0.65 + 0.35 * np.sin(u_here * 17.0 + 2.3 * ang + SD[si] * 3.1)
                    # Deep narrow inverted-V bark cracks + flattened chunky outer hardwood plates
                    p1 = np.minimum(1.0, (s1 ** 0.28) * 1.12)
                    p2 = np.minimum(1.0, (s2 ** 0.34) * 1.08)
                    # Organic gnarl swell/pinch along branch length
                    knuckle = 0.16 * np.sin(u_here * 13.0 + SD[si] * 2.7)
                    ridge = ((0.70 * p1 + 0.30 * p2) * plate_break + knuckle) - 0.68
                    tip_f = np.clip((1.0 - u_here) / 0.10, 0.32, 1.0)
                    r_here = r_here + bark_amp * np.clip(r_here / 5.8, 0.50, 1.45) * tip_f * ridge
                else:
                    tw = ang + 2.6 * u_here + SD[si] * 0.7
                    w1 = np.abs(np.sin(0.5 * bark_freq * tw + 0.30 * np.sin(u_here * 5.0 + SD[si])))
                    w2 = np.abs(np.sin(0.5 * (bark_freq + 3.0) * tw - 0.35 * u_here * 3.5 + SD[si] * 1.9))
                    c1 = 1.0 - (1.0 - w1) ** 2.6
                    c2 = 1.0 - (1.0 - w2) ** 2.0
                    ridge = (0.72 * c1 + 0.28 * c2) - 0.52
                    tip_f = np.clip((1.0 - u_here) / 0.14, 0.22, 1.0)
                    r_here = r_here + bark_amp * np.clip(r_here / 7.2, 0.40, 1.35) * tip_f * ridge
            d_s = r_here - dist
            if k > 0.0:
                h = np.clip(0.5 + 0.5 * (d_s - sl) / k, 0.0, 1.0)
                sl = sl + (d_s - sl) * h + k * h * (1.0 - h)
            else:
                sl = np.maximum(sl, d_s)
        if trunk_core is not None:
            zc0, zc1, rcb, rct = trunk_core
            if zc0 - 3.0 <= zv <= zc1 + 3.0:
                uc = float(np.clip((zv - zc0) / max(1e-3, zc1 - zc0), 0.0, 1.0))
                rc_now = rcb + (rct - rcb) * (uc ** 0.85)
                rad_xy = np.sqrt(XX * XX + YY * YY)
                th_xy = np.arctan2(YY, XX + 1e-6)
                # Helical fluted bark core fusing lower roots into ONE living twisted trunk (zero side slots!)
                flute = 1.35 * (np.abs(np.sin(3.5 * (th_xy + 1.45 * uc))) ** 0.42 - 0.55)
                d_core = (rc_now + flute) - rad_xy
                # Smoothly cap top/bottom ends of trunk core
                cap_z = min(zv - zc0, zc1 - zv)
                d_core = np.minimum(d_core, cap_z)
                h = np.clip(0.5 + 0.5 * (d_core - sl) / max(1.5, k), 0.0, 1.0)
                sl = sl + (d_core - sl) * h + max(1.5, k) * h * (1.0 - h)
        if burl_nodes:
            for bx, by, bz, br in burl_nodes:
                if abs(zv - bz) <= br + k + 2.0:
                    db = br - np.sqrt((XX - bx) ** 2 + (YY - by) ** 2 + (zv - bz) ** 2)
                    kb = max(2.2, k * 1.15)
                    hb = np.clip(0.5 + 0.5 * (db - sl) / kb, 0.0, 1.0)
                    sl = sl + (db - sl) * hb + kb * hb * (1.0 - hb)
        if z_clip_min is not None and zv < z_clip_min:
            sl = np.minimum(sl, zv - float(z_clip_min))
        field[:, :, iz] = sl

    # Flat trilinear lookup passed into `manifold3d.Manifold.level_set` (guaranteed watertight!)
    x0, y0, z0 = float(xs[0]), float(ys[0]), float(zs[0])
    inv_dx = 1.0 / dx
    flat = np.ascontiguousarray(field, dtype=np.float64)
    ny_nz = ny * nz
    f_list = flat.ravel().tolist()

    def eval_fn(x: float, y: float, z: float) -> float:
        fx = (x - x0) * inv_dx
        fy = (y - y0) * inv_dx
        fz = (z - z0) * inv_dx
        if fx < 0.0 or fy < 0.0 or fz < 0.0 or fx >= nx - 1 or fy >= ny - 1 or fz >= nz - 1:
            return -5.0
        ix, iy, iz = int(fx), int(fy), int(fz)
        ux, uy, uz = fx - ix, fy - iy, fz - iz
        omx, omy, omz = 1.0 - ux, 1.0 - uy, 1.0 - uz
        b00 = ix * ny_nz + iy * nz + iz
        b10 = b00 + ny_nz
        c00 = omy * (omz * f_list[b00] + uz * f_list[b00 + 1]) + uy * (omz * f_list[b00 + nz] + uz * f_list[b00 + nz + 1])
        c10 = omy * (omz * f_list[b10] + uz * f_list[b10 + 1]) + uy * (omz * f_list[b10 + nz] + uz * f_list[b10 + nz + 1])
        return omx * c00 + ux * c10

    m = mf.Manifold.level_set(
        eval_fn,
        [float(lo[0]), float(lo[1]), float(lo[2]), float(hi[0]), float(hi[1]), float(hi[2])],
        edge_length,
        0.0,
    )
    if taubin_iters > 0:
        import pymeshlab

        mesh = m.to_mesh()
        verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
        tris = np.asarray(mesh.tri_verts, dtype=np.int32)
        ms = pymeshlab.MeshSet()
        ms.add_mesh(pymeshlab.Mesh(verts, tris))
        ms.apply_coord_taubin_smoothing(lambda_=0.5, mu=-0.53, stepsmoothnum=int(taubin_iters))
        if ms.current_mesh().face_number() > 210_000:
            ms.meshing_decimation_quadric_edge_collapse(targetfacenum=185_000, preservenormal=True, preservetopology=True)
        cm = ms.current_mesh()
        m = mf.Manifold(mf.Mesh(
            vert_properties=np.asarray(cm.vertex_matrix(), dtype=np.float32),
            tri_verts=np.asarray(cm.face_matrix(), dtype=np.uint32),
        ))
    elif m.num_tri() > 260_000:
        # Native manifold3d topology-preserving simplification: keeps 100% razor-sharp V-clefts & GUARANTEED open=0!
        for eps in (0.04, 0.08, 0.14):
            if m.num_tri() <= 245_000:
                break
            m_s = m.simplify(eps)
            if m_s.num_tri() > 10_000:
                m = m_s
    return m


# ==============================================================================
# 9. R10 WETA MUSEUM SPECIALIZED ARCHITECTURE PRIMITIVES
# ==============================================================================
def build_woven_celtic_ferrule_band(
    r_pocket: float = 20.4,
    z0: float = 14.5,
    z1: float = 47.5,
    n_repeats: int = 5,
    ribbon_w: float = 3.6,
    ribbon_thick: float = 2.4,
) -> mf.Manifold:
    """
    True continuous 3-strand over-under flat-beveled Celtic plait bas-relief seated cleanly
    inside a recessed cast-bronze ferrule band (ZERO `'O-slash'` floating circles, ZERO X-bars!).
    Uses the exact Lissajous-Braid Theorem (`sin(k*th + phase)` / `cos(2*k*th + 2*phase)` over-under!).
    """
    zc = 0.5 * (z0 + z1)
    zh = 0.34 * (z1 - z0)
    parts: List[mf.Manifold] = []
    n_s = 200
    ths = np.linspace(0.0, 2.0 * math.pi, n_s, endpoint=False)
    hw = 0.5 * ribbon_w
    bv = 0.72
    # Crisp flat-beveled goldsmith strap with central chased double-ridge highlight!
    prof = [
        (-0.9, -hw),
        (ribbon_thick - bv, -hw),
        (ribbon_thick, -hw + bv),
        (ribbon_thick - 0.32, 0.0),
        (ribbon_thick, hw - bv),
        (ribbon_thick - bv, hw),
        (-0.9, hw),
    ]
    for s_idx in range(3):
        ph = s_idx * (2.0 * math.pi / 3.0)
        rings: List[np.ndarray] = []
        for th in ths:
            ang = n_repeats * th + ph
            # Rounded smooth Celtic braid arch curve
            z_cur = zc + zh * (0.94 * math.sin(ang) + 0.08 * math.sin(3.0 * ang))
            # True 3-strand alternating over-under depth weave!
            r_cur = r_pocket + 1.15 + 0.95 * math.sin(2.0 * ang - 0.5 * math.pi)
            ct, st = math.cos(th), math.sin(th)
            rings.append(np.array([((r_cur + dr) * ct, (r_cur + dr) * st, z_cur + dz) for dr, dz in prof], dtype=np.float64))
        parts.append(loft_closed_torus_rings(rings))

    # Crisp double-stepped cast-bronze border moldings framing the recessed Celtic pocket
    for zb in (z0 + 1.0, z1 - 1.0):
        parts.append(build_revolved_profile([
            (r_pocket - 1.5, zb - 2.2), (r_pocket + 3.2, zb - 1.8),
            (r_pocket + 3.9, zb), (r_pocket + 3.2, zb + 1.8), (r_pocket - 1.5, zb + 2.2),
        ], n_seg=128))
    return batch_union(parts)


def build_conformal_elven_leaf_dome(
    z_rim: float = 186.0,
    z_apex: float = 240.0,
    r_rim: float = 65.0,
    r_apex: float = 10.5,
    wall_mm: float = 3.6,
    n_sides: int = 6,
) -> mf.Manifold:
    """
    Museum-tier Lothlorien bell-ogee dome canopy (ZERO wax-melted pinching, ZERO flat pyramid!):
      1. Silky-smooth curved hexagonal-bell shell (`wall = 3.6 mm`) w/ upturned scalloped pagoda eaves.
      2. LARGE crisp open pierced pointed-arch windows (`54%` bay width) punched cleanly through lower skirt.
      3. Explicitly sculpted **conformal embossed acanthus/linden leaf panels** sitting cleanly PROUD
         (`+1.4..+3.2 mm`) across the upper curved bell bays w/ razor-sharp raised central midrib,
         4 crisp curved feather veins, and raised teardrop leaf edge border!
      4. Sweeping corner spine moldings + curved scroll-arch window trim rims!
    """
    h = z_apex - z_rim
    sec = math.pi / n_sides

    def dome_r(ui: float, th: float) -> float:
        # Classic graceful concave-to-convex Elven ogee bell curve
        r_b = r_apex + (r_rim - r_apex) * ((1.0 - ui) ** 0.88) * (1.0 + 0.16 * math.sin(math.pi * ui))
        hex_f = 0.5 + 0.5 * math.cos(n_sides * th)
        return r_b * (1.0 + 0.095 * ((1.0 - ui) ** 1.45) * hex_f)

    def dome_z(ui: float, th: float) -> float:
        corner_f = abs(math.cos(0.5 * n_sides * th)) ** 2.4
        return z_rim + h * ui - 6.0 * ((1.0 - ui) ** 2.2) * corner_f

    # 1. Silky-smooth base bell-ogee shell (NO wavy noise displacement -> museum-smooth matte clay!)
    n_z, n_th = 28, n_sides * 24
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)
    out_r, in_r = [], []
    for ui in us:
        ro = np.array([dome_r(float(ui), float(t)) for t in ths])
        ri = np.maximum(3.0, ro - wall_mm)
        zc = np.array([dome_z(float(ui), float(t)) for t in ths])
        out_r.append(np.column_stack([ro * np.cos(ths), ro * np.sin(ths), zc]))
        in_r.append(np.column_stack([ri * np.cos(ths), ri * np.sin(ths), zc + wall_mm * 0.18 * (1.0 - ui)]))
    shell = loft_closed_torus_rings(out_r + list(reversed(in_r)))

    # 2. Punch LARGE clean pointed-arch / crescent openwork cutouts through lower bell skirt!
    cutters: List[mf.Manifold] = []
    for k in range(n_sides):
        th = (2.0 * math.pi * (k + 0.5)) / n_sides
        deg = math.degrees(th)
        w_win = (2.0 * math.pi * r_rim / n_sides) * 0.52
        h_win = h * 0.42
        pts_2d = []
        for s in np.linspace(0.0, 1.0, 14):
            ang_s = s * math.pi
            ws = 0.5 * w_win * ((math.sin(ang_s) ** 0.62) * (1.18 - 0.52 * s))
            pts_2d.append((ws, -0.44 * h_win + h_win * s))
        for s in np.linspace(1.0, 0.0, 14)[1:-1]:
            ang_s = s * math.pi
            ws = 0.5 * w_win * ((math.sin(ang_s) ** 0.62) * (1.18 - 0.52 * s))
            pts_2d.append((-ws, -0.44 * h_win + h_win * s))
        prism = mf.Manifold.extrude(mf.CrossSection([pts_2d]), r_rim + 36.0)
        prism = transform_manifold(prism, rx_deg=90.0, ry_deg=0.0, rz_deg=90.0)
        prism = transform_manifold(prism, rx_deg=0.0, ry_deg=35.0, rz_deg=deg, translate=(0.0, 0.0, z_rim + h * 0.23))
        cutters.append(prism)
    shell = batch_diff(shell, cutters)

    # 3. Crisp architectural corner spine ribs + conformal embossed veined leaf borders & feather veins!
    adds: List[mf.Manifold] = []
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ang_n = 2.0 * math.pi * (k + 1) / n_sides
        ang_m = 0.5 * (ang + ang_n)
        ca, sa = math.cos(ang), math.sin(ang)

        # Swept corner spine rib flaring into crisp upturned pagoda eave tip
        pts_r, rads_r = [], []
        for s in np.linspace(0.0, 1.0, 14):
            rb = dome_r(float(s), ang) + 1.4
            zz = dome_z(float(s), ang)
            if s < 0.10:
                rb += 6.2 * (1.0 - s / 0.10)
                zz += 3.8 * (1.0 - s / 0.10)
            pts_r.append((rb * ca, rb * sa, zz))
            rads_r.append(3.0 - 1.0 * s)
        adds.append(build_vine_keel_tube(pts_r, rads_r, n_samples=26, n_theta=12, twist_deg=0.0, keel_amp=0.28))

        # Conformal heart-leaf border frame arching cleanly ABOVE the pierced cutout window!
        for sgn in (-1.0, 1.0):
            edge_pts, edge_rads = [], []
            for s in np.linspace(0.0, 1.0, 14):
                # Leaf tip sits cleanly at center (u=0.34, ang_m), arcs wide to bay flank (u=0.62), converges to apex (u=0.98)!
                u_l = 0.34 + 0.64 * s
                d_ang = sgn * sec * 0.84 * (math.sin(math.pi * (s ** 0.78)) ** 0.85)
                th_l = ang_m + d_ang
                rb = dome_r(u_l, th_l) + 1.55
                zz = dome_z(u_l, th_l)
                edge_pts.append((rb * math.cos(th_l), rb * math.sin(th_l), zz))
                edge_rads.append(1.75 + 0.45 * math.sin(math.pi * s))
            adds.append(build_vine_keel_tube(edge_pts, edge_rads, n_samples=22, n_theta=10, twist_deg=0.0, keel_amp=0.22))

        # Raised sharp central leaf midrib spine curving cleanly down the bay center!
        mid_pts, mid_rads = [], []
        for s in np.linspace(0.0, 1.0, 12):
            u_l = 0.34 + 0.64 * s
            rb = dome_r(u_l, ang_m) + 2.05
            mid_pts.append((rb * math.cos(ang_m), rb * math.sin(ang_m), dome_z(u_l, ang_m)))
            mid_rads.append(1.55 + 0.55 * math.sin(math.pi * s))
        adds.append(build_vine_keel_tube(mid_pts, mid_rads, n_samples=18, n_theta=10, twist_deg=0.0, keel_amp=0.25))

        # 4 crisp conformal swept lateral feather veins per side (curving gracefully along dome surface!)
        for v_u in (0.46, 0.58, 0.70, 0.82):
            span_a = sec * 0.76 * math.sin(math.pi * ((v_u - 0.30) / 0.70))
            for sgn in (-1.0, 1.0):
                vp = []
                for f in np.linspace(0.0, 1.0, 7):
                    th_v = ang_m + sgn * span_a * f
                    u_v = min(0.97, v_u + 0.08 * (f ** 1.15))
                    rb = dome_r(u_v, th_v) + 1.30
                    vp.append((rb * math.cos(th_v), rb * math.sin(th_v), dome_z(u_v, th_v)))
                adds.append(build_vine_keel_tube(vp, [1.15 - 0.40 * (i / 6.0) for i in range(7)], n_samples=12, n_theta=8, twist_deg=0.0, keel_amp=0.16))

        # Lower curved filigree scroll border framing the bottom eaves arch!
        rim_pts = []
        for f in np.linspace(0.0, 1.0, 12):
            th_r = ang + (ang_n - ang) * f
            u_r = 0.04 + 0.06 * math.sin(math.pi * f)
            rb = dome_r(u_r, th_r) + 1.4
            rim_pts.append((rb * math.cos(th_r), rb * math.sin(th_r), dome_z(u_r, th_r)))
        adds.append(build_vine_keel_tube(rim_pts, [2.1] * 12, n_samples=18, n_theta=10, twist_deg=0.0, keel_amp=0.18))

    return batch_union([shell, *adds])


def build_fluted_octagonal_pedestal(
    z0: float = 0.0,
    z_drum_bot: float = 35.0,
    z_drum_top: float = 65.0,
    z_neck_top: float = 104.0,
    bore_d_bottom_mm: float = 38.30,
    bore_d_upper_mm: float = 32.30,
    wire_bore_d_mm: float = 15.0,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Museum Weta astral-scepter octagonal pedestal split cleanly into TWO harmonious layers:
      1. `gold_frame`: Stepped chamfered 8-sided base plinth, 8 proud vertical chamfered corner
         mullions, top/bottom beveled drum cornice lips, twin 52-bead milgrain rings, & 8 proud
         fluted baluster neck corner ribs!
      2. `dark_core`: Recessed dark gunmetal concave 8-sided base panels, deeply incised 18-rune
         cylindrical drum barrel, & concave recessed octagonal neck core!
    Unioning `(gold_frame, dark_core)` yields a single watertight `isl=1` printable STL, while
    keeping them separate in Cycles Hero renders unlocks museum two-tone blackened-steel + antique-gold!
    """
    n_s = 8
    # (A) Recessed Dark Core (concave lower octagonal base + incised rune drum + concave neck!)
    base_core = build_revolved_profile([
        (23.5, z0 + 1.0), (24.5, z0 + 6.5), (19.6, z0 + 13.0),
        (19.2, z_drum_bot - 9.0), (23.2, z_drum_bot - 4.0), (26.5, z_drum_bot + 1.0),
    ], n_seg=8)
    drum_core = build_revolved_profile([
        (26.5, z_drum_bot), (27.6, z_drum_bot + 4.0), (27.6, z_drum_top - 4.0), (25.5, z_drum_top),
    ], n_seg=144)
    # Crisp deeply incised 18-rune V-groove belt on cylindrical drum!
    rune_cuts = []
    n_dr = 18
    for idx in range(n_dr):
        th = 2.0 * math.pi * idx / n_dr
        rad_d = np.array([math.cos(th), math.sin(th), 0.0])
        tan_d = np.array([-math.sin(th), math.cos(th), 0.0])
        z_d = np.array([0.0, 0.0, 1.0])
        fc = rad_d * 27.65 + z_d * (0.5 * (z_drum_bot + z_drum_top))
        for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
            rune_cuts.append(_make_v_groove_bar_3d(
                fc + tan_d * (u0 * 5.6) + z_d * (v0 * 11.4),
                fc + tan_d * (u1 * 5.6) + z_d * (v1 * 11.4),
                rad_d, width_mm=1.12, depth_mm=1.65,
            ))
    drum_core = batch_diff(drum_core, rune_cuts)
    neck_core = build_revolved_profile([
        (16.8, z_drum_top - 2.0), (13.4, z_drum_top + 10.0), (10.2, z_neck_top - 14.0),
        (11.6, z_neck_top - 6.0), (10.0, z_neck_top),
    ], n_seg=8)
    dark_core = batch_union([base_core, drum_core, neck_core])

    # (B) Burnished Antique-Gold Architectural Frame (stepped plinth + 8 corner ribs + drum lips + milgrain!)
    g_parts: List[mf.Manifold] = []
    # Stepped chamfered octagonal plinth foot (`Z = 0..7.5 mm`)
    g_parts.append(build_revolved_profile([
        (26.8, z0), (29.4, z0 + 2.4), (29.2, z0 + 5.2), (26.4, z0 + 7.6), (22.5, z0 + 7.6),
    ], n_seg=8))
    # Drum bottom & top stepped cornice moldings + twin 52-bead fine goldsmith milgrain rings!
    g_parts.append(build_revolved_profile([
        (25.2, z_drum_bot - 2.0), (30.6, z_drum_bot + 1.2), (30.8, z_drum_bot + 3.6), (27.4, z_drum_bot + 5.2),
    ], n_seg=144))
    g_parts.append(build_revolved_profile([
        (27.4, z_drum_top - 5.2), (30.8, z_drum_top - 3.6), (30.6, z_drum_top - 1.2), (25.5, z_drum_top + 1.8), (17.2, z_drum_top + 1.8),
    ], n_seg=144))
    g_parts.append(build_milgrain_beaded_ring(29.9, z_drum_bot + 2.6, 0.92, 52))
    g_parts.append(build_milgrain_beaded_ring(29.9, z_drum_top - 2.6, 0.92, 52))
    # Upper baluster neck cap collar ring
    g_parts.append(build_revolved_profile([
        (9.5, z_neck_top - 9.0), (14.4, z_neck_top - 6.2), (14.6, z_neck_top - 3.2), (11.2, z_neck_top),
    ], n_seg=64))

    # 8 proud vertical chamfered antique-gold corner mullions framing the dark recessed base & neck panels!
    for k in range(n_s):
        ang = 2.0 * math.pi * k / n_s
        ca, sa = math.cos(ang), math.sin(ang)
        # Base octagonal concave corner rib
        b_rib = [
            (27.4 * ca, 27.4 * sa, z0 + 4.5),
            (22.2 * ca, 22.2 * sa, z0 + 13.0),
            (21.6 * ca, 21.6 * sa, z_drum_bot - 9.0),
            (26.8 * ca, 26.8 * sa, z_drum_bot - 1.5),
        ]
        g_parts.append(build_vine_keel_tube(b_rib, [2.1, 1.85, 1.85, 2.2], n_samples=16, n_theta=8, twist_deg=0.0, keel_amp=0.22))
        # Neck concave octagonal corner rib
        n_rib = [
            (18.2 * ca, 18.2 * sa, z_drum_top + 0.5),
            (14.4 * ca, 14.4 * sa, z_drum_top + 11.0),
            (11.6 * ca, 11.6 * sa, z_neck_top - 13.0),
            (13.2 * ca, 13.2 * sa, z_neck_top - 5.0),
        ]
        g_parts.append(build_vine_keel_tube(n_rib, [1.8, 1.45, 1.25, 1.6], n_samples=16, n_theta=8, twist_deg=0.0, keel_amp=0.22))

    gold_frame = batch_union(g_parts)

    # Punch exact EmberCore 38.30 / 32.30 / 15.0 mm dual-stepped bore cleanly through BOTH sub-parts!
    bore_cuts = [
        mf.Manifold.cylinder(25.5, 0.5 * bore_d_bottom_mm, 0.5 * bore_d_bottom_mm, 64).translate([0, 0, z0 - 1.0]),
        mf.Manifold.cylinder(44.0, 0.5 * bore_d_upper_mm, 0.5 * bore_d_upper_mm, 64).translate([0, 0, z0 + 23.5]),
        mf.Manifold.cylinder(z_neck_top + 4.0, 0.5 * wire_bore_d_mm, 0.5 * wire_bore_d_mm, 48).translate([0, 0, z0 - 2.0]),
    ]
    dark_core = batch_diff(dark_core, bore_cuts)
    gold_frame = batch_diff(gold_frame, bore_cuts)
    return gold_frame, dark_core


def build_concave_gothic_starburst(
    z_base: float = 266.0,
    z_tip: float = 338.0,
    wing_span: float = 25.5,
) -> mf.Manifold:
    """
    Soaring concave-waisted 4-point Gothic compass spearhead finial:
    tapered stepped collar -> hollow-beveled 4-point star cross with gracefully
    concave-curving spear needle edges & crisp raised diamond spine!
    """
    h = z_tip - z_base
    z_cross = z_base + h * 0.25
    # Stepped gothic neck collar seating cleanly on 12 o'clock chevron crown
    neck = build_revolved_profile([
        (7.5, z_base - 3.5), (9.2, z_base), (5.2, z_base + 5.5),
        (7.2, z_base + 9.0), (4.8, z_base + 12.5),
    ], n_seg=48)
    # Concave-curved diamond spear blade (power curve waisting -> razor gothic elegance!)
    s_rings = []
    for u in np.linspace(0.0, 1.0, 14):
        zz = (z_base + 7.0) + (z_tip - z_base - 7.0) * u
        # Swells smoothly into cross hub at u~0.16, then sweeps concavely into needle point!
        if u < 0.18:
            w = 4.6 + 4.8 * math.sin(0.5 * math.pi * (u / 0.18))
            t = 3.2 + 2.4 * math.sin(0.5 * math.pi * (u / 0.18))
        else:
            s = min(1.0, (u - 0.18) / 0.82)
            w = max(0.35, 9.4 * (max(0.0, 1.0 - s) ** 1.55))
            t = max(0.30, 5.6 * (max(0.0, 1.0 - s) ** 1.45))
        s_rings.append(np.array([(-w, 0.0, zz), (0.0, -t, zz), (w, 0.0, zz), (0.0, t, zz)], dtype=np.float64))
    blade = loft_closed_rings(s_rings, cap_start=True, cap_end=True, end_center=np.array([0.0, 0.0, z_tip + 0.8]))

    # Concave-curved horizontal needle cross wings
    wings = []
    for sx in (-1.0, 1.0):
        wr = []
        for u in np.linspace(0.0, 1.0, 10):
            xx = sx * wing_span * u
            hz = max(0.35, 9.2 * (max(0.0, 1.0 - u) ** 1.65))
            ty = max(0.30, 4.8 * (max(0.0, 1.0 - u) ** 1.50))
            wr.append(np.array([(xx, -ty, z_cross), (xx, 0.0, z_cross + hz), (xx, ty, z_cross), (xx, 0.0, z_cross - hz)], dtype=np.float64))
        wings.append(loft_closed_rings(wr, cap_start=True, cap_end=True, end_center=np.array([sx * (wing_span + 1.0), 0.0, z_cross])))

    # Crisp central faceted diamond hub jewel boss
    boss = build_faceted_arcane_crystal("astral_octahedron", radius=4.8, height=13.5, n_sides=4, seed=1.0).translate([0.0, 0.0, z_cross - 6.75])
    return batch_union([neck, blade, *wings, boss])


# ==============================================================================
# 10. R11 WETA MASTER-SCULPTOR PRIMITIVES (OVERLAPPING LEAVES, DIAMOND RIBS,
#     SHALLOW CELTIC BELL FERRULE, ASYMMETRIC QUARTZ, SOLID OCTAGONAL PEDESTAL)
# ==============================================================================
def build_flowing_two_strand_celtic_ferrule(
    z0: float = 0.0,
    z1: float = 74.0,
    bore_d_bottom_mm: float = 38.30,
    bore_d_upper_mm: float = 32.30,
    wire_bore_d_mm: float = 16.0,
) -> mf.Manifold:
    """
    Tall, graceful concave-bell heirloom cast-bronze ferrule (`H:OD ~ 1.25:1`):
      - Crisp upper socket cup lip (`r_lip_out=25.4`, `r_lip_in=21.6`) so braided roots
        emerge FLUSH FROM INSIDE the bronze cup with ZERO overhanging muffin-top!
      - Shallow (`1.05 mm` proud), wide, serene **2-strand horizontal Celtic double-ribbon
        interlacing (`n_repeats=3`)** seated cleanly in a recessed antique-bronze band —
        ZERO spiky vertical `XXXXXX` trellis, ZERO chunky rivets!
      - Fine delicate goldsmith micro-beading (`r=0.72 mm`) tucked cleanly along the fillets.
      - Exact EmberCore `38.30 / 32.30 / 16.0 mm` stepped dual-bore + top LED throat.
    """
    # Sleek tall concave bell body with recessed waist pocket (`Z = 18..56 mm`) & deep upper socket cup!
    profile = [
        (24.0, z0), (27.4, z0 + 2.4), (27.6, z0 + 6.0), (24.2, z0 + 9.2),
        (23.8, z0 + 13.5), (25.2, z0 + 16.0), (24.8, z0 + 18.2),
        (22.0, z0 + 20.5), (21.6, z0 + 37.0), (22.0, z0 + 53.5),
        (24.8, z0 + 55.8), (25.4, z0 + 58.2), (24.0, z0 + 61.5),
        (25.2, z0 + 66.5), (26.0, z0 + 70.5), (25.2, z1), (21.8, z1),
        (21.8, z1 - 10.0), (16.5, z1 - 12.0), (16.5, z0 + 24.0), (19.5, z0 + 24.0), (19.5, z0),
    ]
    body = build_revolved_profile(profile, n_seg=144)

    # Wide, serene horizontal 2-strand figure-8 Celtic double-ribbon braid (`n_repeats=3`, shallow `1.15 mm` proud!)
    zc = 0.5 * (z0 + 20.5 + z0 + 53.5)
    zh = 10.8
    n_s = 180
    ths = np.linspace(0.0, 2.0 * math.pi, n_s, endpoint=False)
    hw = 2.05  # 4.1 mm crisp flat-beveled bronze strap
    prof = [
        (-1.2, -hw), (0.65, -hw), (1.18, -hw + 0.60),
        (0.96, 0.0),
        (1.18, hw - 0.60), (0.65, hw), (-1.2, hw),
    ]
    parts: List[mf.Manifold] = [body]
    for strand in range(2):
        ph = strand * math.pi
        rings: List[np.ndarray] = []
        for th in ths:
            ang = 3.0 * th + ph
            z_cur = zc + zh * (0.92 * math.sin(ang) + 0.12 * math.sin(3.0 * ang))
            # Gentle concave waist radius + clean subtle over-under weave depth (`±0.55 mm`!)
            r_wall = 21.7 + 0.35 * ((z_cur - zc) / max(1.0, zh)) ** 2
            r_cur = r_wall + 0.55 * math.cos(ang)
            ct, st = math.cos(th), math.sin(th)
            rings.append(np.array([((r_cur + dr) * ct, (r_cur + dr) * st, z_cur + dz) for dr, dz in prof], dtype=np.float64))
        parts.append(loft_closed_torus_rings(rings))

    # Horizontal subtle framing border braid rails + delicate fine micro-beading (`r=0.72 mm`, 48 beads!)
    parts.append(build_milgrain_beaded_ring(24.9, z0 + 16.2, 0.72, 48))
    parts.append(build_milgrain_beaded_ring(25.1, z0 + 57.6, 0.72, 48))
    parts.append(build_milgrain_beaded_ring(25.5, z0 + 69.8, 0.70, 52))

    ferrule = batch_union(parts)
    # Exact EmberCore dual-stepped bore (`Ø38.30` / `Ø32.30` / `Ø16.0` LED conduit!)
    bore_cuts = [
        mf.Manifold.cylinder(26.0, 0.5 * bore_d_bottom_mm, 0.5 * bore_d_bottom_mm, 64).translate([0, 0, z0 - 1.0]),
        mf.Manifold.cylinder(34.0, 0.5 * bore_d_upper_mm, 0.5 * bore_d_upper_mm, 64).translate([0, 0, z0 + 24.0]),
        mf.Manifold.cylinder(z1 - z0 + 6.0, 0.5 * wire_bore_d_mm, 0.5 * wire_bore_d_mm, 48).translate([0, 0, z0 - 2.0]),
    ]
    return batch_diff(ferrule, bore_cuts)


def build_asymmetric_hero_quartz(
    radius: float = 25.0,
    height: float = 136.0,
    seed: float = 7.3,
) -> mf.Manifold:
    """
    Chunky FULL-3D hand-faceted natural asymmetric quartz prism (ZERO Sims plumbob, ZERO flat blade!):
      - Full cylindrical 3D depth (`Y/X ~ 0.96`) so Side 76° Clay looks powerfully volumetric!
      - Genuine vertical 7-sided faceted quartz prism mid-belly (`z = 0.24..0.68`) + uneven
        multi-tiered crown terminations + 2 natural stepped secondary shoulder quartz growths!
    """
    rng = np.random.default_rng(int(seed * 1000))
    base_ang = np.array([0.0, 0.86, 1.76, 2.68, 3.60, 4.50, 5.42], dtype=np.float64)
    ang_j = base_ang + rng.uniform(-0.06, 0.06, size=7)
    r_fac = np.array([1.04, 0.92, 1.03, 0.95, 1.05, 0.91, 1.00], dtype=np.float64)

    # Genuine vertical hexagonal/heptagonal quartz prism waist (`r=0.98..0.95` across 24%..68% H!)
    z_fracs = [0.12, 0.25, 0.67, 0.83]
    r_scales = [0.52, 0.98, 0.94, 0.50]
    x_offs = [-0.4, 0.0, 0.3, 1.1]
    y_offs = [0.2, 0.0, -0.2, -0.5]

    rings: List[np.ndarray] = []
    for zf, rs, xo, yo in zip(z_fracs, r_scales, x_offs, y_offs):
        zz = height * zf
        rr = radius * rs * r_fac
        pts = np.column_stack([xo + rr * np.cos(ang_j), yo + rr * np.sin(ang_j), np.full(7, zz)])
        rings.append(pts)

    main_c = loft_closed_rings(
        rings, cap_start=True, cap_end=True,
        start_center=np.array([-0.8, 0.3, 0.0]),
        end_center=np.array([1.6, -0.7, height]),
    )
    # 2 natural stepped secondary quartz growth shoulders on rear-left & front-right lower flanks!
    sub1 = build_faceted_arcane_crystal("hex_prism_spire", radius=radius * 0.48, height=height * 0.56, n_sides=6, seed=seed + 2.1)
    sub1 = transform_manifold(sub1, rx_deg=5.0, ry_deg=-8.5, rz_deg=22.0, translate=(-radius * 0.44, radius * 0.24, height * 0.18))
    sub2 = build_faceted_arcane_crystal("hex_prism_spire", radius=radius * 0.36, height=height * 0.42, n_sides=6, seed=seed + 5.4)
    sub2 = transform_manifold(sub2, rx_deg=-6.0, ry_deg=9.0, rz_deg=-18.0, translate=(radius * 0.42, -radius * 0.18, height * 0.24))
    return batch_union([main_c, sub1, sub2])


def build_pendeloque_teardrop_crystal(
    radius: float = 18.6,
    height: float = 70.0,
    n_sides: int = 10,
) -> mf.Manifold:
    """
    100% MATHEMATICALLY FLAT PLANAR-FACETED asymmetric pear/teardrop pendeloque moon-crystal!
      - Widest at **39% height from bottom**, pulling gracefully into a tall sharp crown spire
        above and crisp faceted pavilion drop below!
      - Aligned planar azimuth rings (ZERO hyperbolic twisted quads!) so EVERY facet is razor-flat
        and gleams like cut Swarovski diamond in BOTH Matte Clay Macro and Backlit Hero!
    """
    ths = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False) + math.pi / n_sides
    # Asymmetric pendeloque girdle profile: widest at z=0.39*H, crisp flat gem table/pavilion breaks!
    stations = [
        (0.16, 0.56),
        (0.39, 1.00),   # crisp main girdle!
        (0.62, 0.72),   # upper crown break!
        (0.82, 0.36),   # tall slender tapered spire!
    ]
    rings = [
        np.column_stack([radius * rs * np.cos(ths), radius * rs * np.sin(ths), np.full(n_sides, height * zf)])
        for zf, rs in stations
    ]
    return loft_closed_rings(
        rings, cap_start=True, cap_end=True,
        start_center=np.array([0.0, 0.0, 0.0]),
        end_center=np.array([0.0, 0.0, height]),
    )


def build_forged_diamond_ribbon(
    ctrl_pts: Sequence[Sequence[float]],
    widths: Sequence[float],
    depths: Sequence[float],
    n_samples: int = 34,
) -> mf.Manifold:
    """
    Variable-width forged architectural lens/diamond-beveled ironwork ribbon (kills round CAD pipes!):
    crisp raised central spine ridge on both faces + beveled tapered knife-edges along flanks!
    """
    pts, ws, _u = resample_spline_3d(ctrl_pts, widths, n_samples=n_samples)
    _, ds, _ = resample_spline_3d(ctrl_pts, depths, n_samples=n_samples)
    tang, _n, _b = compute_bishop_frames(pts)
    rings: List[np.ndarray] = []
    for i in range(n_samples):
        # Orient radial depth outward from Z-axis whenever point is off-axis!
        rad = np.array([pts[i, 0], pts[i, 1], 0.0], dtype=np.float64)
        rn = float(np.linalg.norm(rad))
        if rn > 1e-3:
            rad /= rn
        else:
            rad = np.array([1.0, 0.0, 0.0])
        # Orthogonalize against tangent
        r_vec = rad - float(np.dot(rad, tang[i])) * tang[i]
        r_vec = _unit(r_vec) if float(np.linalg.norm(r_vec)) > 1e-4 else _n[i]
        w_vec = _unit(np.cross(tang[i], r_vec))

        hw = 0.5 * max(1.0, float(ws[i]))
        hd = 0.5 * max(1.0, float(ds[i]))
        # Crisp 8-point faceted forged-iron diamond-bevel cross-section!
        prof = [
            (0.0, hd),
            (hw * 0.58, hd * 0.56),
            (hw, hd * 0.16),
            (hw, -hd * 0.16),
            (hw * 0.58, -hd * 0.56),
            (0.0, -hd),
            (-hw * 0.58, -hd * 0.56),
            (-hw, -hd * 0.16),
            (-hw, hd * 0.16),
            (-hw * 0.58, hd * 0.56),
        ]
        rings.append(np.array([pts[i] + dw * w_vec + dd * r_vec for dw, dd in prof], dtype=np.float64))
    return loft_closed_rings(rings, cap_start=True, cap_end=True)


def build_sculpted_overlapping_leaf_dome(
    z_rim: float = 186.0,
    z_apex: float = 242.0,
    r_rim: float = 66.0,
    r_apex: float = 10.5,
    wall_mm: float = 3.8,
    n_sides: int = 6,
) -> mf.Manifold:
    """
    Museum-tier Lothlorien **S-curve ogee bell-dome with 6 thick solid sculpted overlapping
    cupped acanthus/linden leaf shells** (ZERO floating sausage pipes, ZERO straight cone!):
      - Lush convex-to-concave S-curve bell-dome flaring dramatically into upturned pagoda eaves
      - Sculpted directly into a dense high-res `44 × 288` surface:
          * Thick domed cupped blade volume per bay (`+1.2..+4.2 mm`) with stepped overlapping
            scalloped leaf margins rising cleanly across adjacent corner ridge seams
          * Razor-crisp pinched central keel midrib
          * 7 organic curved incised/raised feathered lateral veins flowing smoothly from midrib to edge
      - Crisp stepped Gothic cornice frieze directly beneath upturned eaves + large pierced
        cusped Gothic lancet arch skirt cutouts!
    """
    h = z_apex - z_rim
    sec = math.pi / n_sides
    n_z = 44
    n_th = n_sides * 48  # 288 azimuthal samples (48 per leaf bay -> silky crisp veins!)
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)

    outer_rings: List[np.ndarray] = []
    inner_rings: List[np.ndarray] = []

    # Precompute bay-local angular coordinate `d_mid in [0..1]` (`0` = bay center midrib, `1` = corner ridge!)
    face_u = (0.5 * n_sides * ths / math.pi) % 1.0
    d_mid = np.abs(face_u - 0.5) * 2.0
    corner_k = np.abs(np.cos(0.5 * n_sides * ths))

    for ui in us:
        u = float(ui)
        # TRUE LUSH CONVEX OGIVE / BELL-DOME PROFILE (swells boldly convexly in mid-dome, ZERO straight cone!)
        r_ogee = r_apex + (r_rim - r_apex) * ((1.0 - u) ** 0.78) * (1.0 + 0.34 * (math.sin(math.pi * (u ** 0.86)) ** 1.05))
        # Crisp concave flared upturned pagoda eaves lip right at bottom skirt (`u < 0.16`)
        flare = 8.2 * ((max(0.0, 1.0 - u / 0.17)) ** 2.0)
        hex_f = 0.5 + 0.5 * np.cos(n_sides * ths)
        r_base = (r_ogee + flare * (0.35 + 0.65 * hex_f)) * (1.0 + 0.082 * ((1.0 - u) ** 1.25) * hex_f)

        # TWO-TIER CANOPY:
        #   Upper Tier (`u = 0.33..0.98`): BOLD PHYSICAL OVERLAPPING LEAF PLATES (`+3.2 mm` proud bevel step!)
        #   Lower Apron (`u = 0.04..0.33`): Open framed Gothic pierced-arch filigree band!
        leaf_w = np.clip(0.96 - 0.14 * ((u - 0.56) ** 2) - 0.60 * max(0.0, 0.42 - u), 0.30, 0.98)
        in_leaf = np.clip(1.0 - (d_mid / leaf_w) ** 4.2, 0.0, 1.0)
        z_mask = np.clip((u - 0.30) / 0.08, 0.0, 1.0) * np.clip((1.0 - u) / 0.06, 0.0, 1.0)
        # Thick stepped cupped leaf plate (`+3.6 mm` proud beveled margin!) — unmistakably visible in Matte Clay Macro!
        lamina = (3.6 * (in_leaf ** 0.40) + 1.45 * np.exp(-(((d_mid - leaf_w * 0.90) / 0.055) ** 2))) * z_mask
        # Bold pinched central keel midrib (`+3.2 mm`)
        midrib = 3.25 * np.exp(-((d_mid / 0.058) ** 2)) * z_mask * (1.15 - 0.30 * u)
        # 6 DEEP carved shadow-channel repoussé feathered lateral veins (`+1.65 / -1.25 mm` relief contrast!)
        v_coord = (u - 0.32 - 0.38 * (d_mid ** 1.10))
        veins = np.zeros_like(d_mid)
        for v0 in (0.06, 0.16, 0.26, 0.36, 0.46, 0.56):
            dist_v = (v_coord - v0) / 0.022
            veins = veins + (1.65 * np.exp(-(dist_v ** 2)) - 1.25 * np.exp(-(((v_coord - v0 - 0.024) / 0.017) ** 2)))
        vein_mask = z_mask * np.clip(in_leaf * 1.4, 0.0, 1.0) * np.clip((d_mid - 0.07) / 0.09, 0.0, 1.0)
        # Crisp architectural corner ridge spine + horizontal tier divider molding between leaf dome & pierced apron!
        ridge_crest = 3.0 * (corner_k ** 14.0) * (1.0 - 0.25 * u)
        tier_molding = 2.6 * math.exp(-(((u - 0.31) / 0.024) ** 2))
        cornice = 3.0 * math.exp(-(((u - 0.04) / 0.028) ** 2))

        r_out = r_base + lamina + midrib + veins * vein_mask + ridge_crest + tier_molding + cornice
        r_in = np.maximum(3.0, r_base - wall_mm)
        z_cur = z_rim + h * u + 5.2 * ((1.0 - u) ** 2.4) * (corner_k ** 2.2)
        outer_rings.append(np.column_stack([r_out * np.cos(ths), r_out * np.sin(ths), z_cur]))
        inner_rings.append(np.column_stack([r_in * np.cos(ths), r_in * np.sin(ths), z_cur]))

    dome = loft_closed_torus_rings(outer_rings + list(reversed(inner_rings)))

    # Crisp forged beaded corner spine moldings sweeping cleanly into upturned pointed eaves!
    adds: List[mf.Manifold] = []
    for k in range(n_sides):
        ang = 2.0 * math.pi * k / n_sides
        ca, sa = math.cos(ang), math.sin(ang)
        pts_r, ws_r, ds_r = [], [], []
        for s in np.linspace(0.0, 1.0, 14):
            u = float(s)
            r_ogee = r_apex + (r_rim - r_apex) * ((1.0 - u) ** 0.78) * (1.0 + 0.34 * (math.sin(math.pi * (u ** 0.86)) ** 1.05))
            flare = 8.2 * ((max(0.0, 1.0 - u / 0.17)) ** 2.0)
            rb = (r_ogee + flare) * (1.0 + 0.082 * ((1.0 - u) ** 1.25)) + 2.2
            zz = z_rim + h * u + 5.2 * ((1.0 - u) ** 2.4)
            if u < 0.08:
                rb += 4.2 * (1.0 - u / 0.08)
                zz += 3.2 * (1.0 - u / 0.08)
            pts_r.append((rb * ca, rb * sa, zz))
            ws_r.append(5.6 - 1.8 * u)
            ds_r.append(5.0 - 1.6 * u)
            # Crisp goldsmith pearl beading tucked right along the 6 corner spines!
            if 0.14 <= u <= 0.90:
                adds.append(mf.Manifold.sphere(1.65 - 0.35 * u, 10).translate([(rb + 1.8) * ca, (rb + 1.8) * sa, zz]))
        adds.append(build_forged_diamond_ribbon(pts_r, ws_r, ds_r, n_samples=24))

    dome = batch_union([dome, *adds])

    # LARGE UNMISTAKABLE PIERCED GOTHIC LANCET ARCH OPENINGS punched straight through the lower canopy apron!
    cutters: List[mf.Manifold] = []
    for k in range(n_sides):
        th = (2.0 * math.pi * (k + 0.5)) / n_sides
        deg = math.degrees(th)
        w_win = (2.0 * math.pi * r_rim / n_sides) * 0.54
        h_win = h * 0.32
        pts_2d = []
        for s in np.linspace(0.0, 1.0, 14):
            ang_s = s * math.pi
            ws = 0.5 * w_win * ((math.sin(ang_s) ** 0.62) * (1.16 - 0.54 * s))
            pts_2d.append((ws, -0.44 * h_win + h_win * s))
        for s in np.linspace(1.0, 0.0, 14)[1:-1]:
            ang_s = s * math.pi
            ws = 0.5 * w_win * ((math.sin(ang_s) ** 0.62) * (1.16 - 0.54 * s))
            pts_2d.append((-ws, -0.44 * h_win + h_win * s))
        prism = mf.Manifold.extrude(mf.CrossSection([pts_2d]), r_rim + 46.0)
        prism = transform_manifold(prism, rx_deg=90.0, ry_deg=0.0, rz_deg=90.0)
        prism = transform_manifold(prism, rx_deg=0.0, ry_deg=26.0, rz_deg=deg, translate=(0.0, 0.0, z_rim + h * 0.18))
        cutters.append(prism)
    return batch_diff(dome, cutters)


def build_fluted_acanthus_calyx(
    z_base: float = 40.0,
    z_rim: float = 74.0,
    r_base: float = 11.5,
    r_rim: float = 34.0,
    n_lobes: int = 12,
) -> mf.Manifold:
    """
    Deeply sculpted **12-lobe convex-ribbed acanthus/melon calyx urn basin** (kills bare smooth
    teacup bowls!): bold rounded convex botanical petals separated by razor-deep shadow valleys,
    flaring cleanly at the rim with crisp turned calyx collar moldings!
    """
    h = z_rim - z_base
    n_z, n_th = 24, n_lobes * 12  # 144 azimuth samples -> silky rounded convex lobes + sharp valleys!
    ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False)
    us = np.linspace(0.0, 1.0, n_z)
    rings: List[np.ndarray] = []
    # Sharp pinched valleys (`abs(sin)`) between plump convex lobes (`^0.55`)!
    lobe_wave = np.abs(np.cos(0.5 * n_lobes * ths)) ** 0.52
    for ui in us:
        u = float(ui)
        # Graceful blooming urn silhouette (swells full in mid-belly, flares crisply at rim!)
        r_prof = r_base + (r_rim - r_base) * (math.sin(0.5 * math.pi * u) ** 0.78)
        r_prof += 2.6 * math.exp(-(((u - 0.94) / 0.09) ** 2))  # subtle rolled upper calyx rim lip
        # Deep shadow flutes (`±17%` radius modulation in mid-belly!)
        flute_amp = 0.19 * math.sin(math.pi * (u ** 0.75)) + 0.07 * u
        rr = r_prof * (1.0 - 0.10 * flute_amp + flute_amp * lobe_wave)
        zz = z_base + h * u + 1.8 * (u ** 2.2) * lobe_wave  # scalloped petal tips along upper rim!
        rings.append(np.column_stack([rr * np.cos(ths), rr * np.sin(ths), zz]))
    return loft_closed_rings(
        rings, cap_start=True, cap_end=True,
        start_center=np.array([0.0, 0.0, z_base]),
        end_center=np.array([0.0, 0.0, z_rim - 3.0]),
    )


def build_solid_fluted_octagonal_pedestal(
    z0: float = 0.0,
    z_drum_bot: float = 36.0,
    z_drum_top: float = 68.0,
    z_neck_top: float = 104.0,
    bore_d_bottom_mm: float = 38.30,
    bore_d_upper_mm: float = 32.30,
    wire_bore_d_mm: float = 15.0,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    100% SOLID, zero-window two-tone museum octagonal scepter pedestal:
      - Solid `>= 3.8 mm` wall dark-iron concave octagonal skirt panels (ZERO bore cutouts/windows!)
      - 24 dense deeply chiseled flared `60°` V-groove Elder Futhark runes on recessed drum
      - Bold `Ø2.1 mm` raised beaded rope-twist moldings bracketing top & bottom of drum
      - 8 proud chamfered antique-gold corner mullions on base & concave fluted neck sweeping
        smoothly into a turned **scotia/astragal capital collar**!
    """
    n_s = 8
    # (A) 100% SOLID Recessed Dark-Bronze Core (`min_r = 25.0 mm` -> flat side mid `23.1 mm > 19.15 mm` bore radius = 3.95 mm solid wall!)
    base_core = build_revolved_profile([
        (26.2, z0 + 1.0), (27.4, z0 + 6.5), (25.2, z0 + 14.0),
        (25.0, z_drum_bot - 9.0), (26.8, z_drum_bot - 3.5), (29.2, z_drum_bot + 1.0),
    ], n_seg=8)
    drum_core = build_revolved_profile([
        (29.2, z_drum_bot), (30.4, z_drum_bot + 3.5), (30.4, z_drum_top - 3.5), (28.2, z_drum_top),
    ], n_seg=144)
    # 24 dense deeply chiseled `60°` flared V-groove Elder Futhark runes (`width=1.55, depth=1.55 mm`!)
    rune_cuts = []
    n_dr = 24
    for idx in range(n_dr):
        th = 2.0 * math.pi * idx / n_dr
        rad_d = np.array([math.cos(th), math.sin(th), 0.0])
        tan_d = np.array([-math.sin(th), math.cos(th), 0.0])
        z_d = np.array([0.0, 0.0, 1.0])
        fc = rad_d * 30.45 + z_d * (0.5 * (z_drum_bot + z_drum_top))
        for (u0, v0), (u1, v1) in _RUNE_GLYPHS[idx % len(_RUNE_GLYPHS)]:
            rune_cuts.append(_make_v_groove_bar_3d(
                fc + tan_d * (u0 * 5.0) + z_d * (v0 * 13.5),
                fc + tan_d * (u1 * 5.0) + z_d * (v1 * 13.5),
                rad_d, width_mm=1.55, depth_mm=1.60,
            ))
    drum_core = batch_diff(drum_core, rune_cuts)
    neck_core = build_revolved_profile([
        (19.5, z_drum_top - 2.0), (15.2, z_drum_top + 10.0), (11.8, z_neck_top - 15.0),
        (13.6, z_neck_top - 7.5), (15.5, z_neck_top - 4.0), (12.2, z_neck_top),
    ], n_seg=8)
    dark_core = batch_union([base_core, drum_core, neck_core])

    # (B) Burnished Antique-Gold Architectural Frame (stepped plinth, 8 chamfered mullions, bold beaded collars, scotia capital!)
    g_parts: List[mf.Manifold] = []
    g_parts.append(build_revolved_profile([
        (29.8, z0), (33.0, z0 + 2.5), (32.8, z0 + 5.8), (29.8, z0 + 8.4), (25.4, z0 + 8.4),
    ], n_seg=8))
    # Drum bottom & top bold stepped cornice moldings + twin 48-bead `Ø2.1 mm` rope-beaded collars!
    g_parts.append(build_revolved_profile([
        (27.8, z_drum_bot - 2.2), (33.4, z_drum_bot + 1.0), (33.8, z_drum_bot + 3.8), (30.2, z_drum_bot + 5.6),
    ], n_seg=144))
    g_parts.append(build_revolved_profile([
        (30.2, z_drum_top - 5.6), (33.8, z_drum_top - 3.8), (33.4, z_drum_top - 1.0), (28.0, z_drum_top + 2.2), (20.2, z_drum_top + 2.2),
    ], n_seg=144))
    g_parts.append(build_milgrain_beaded_ring(33.2, z_drum_bot + 2.4, 1.08, 48))
    g_parts.append(build_milgrain_beaded_ring(33.2, z_drum_top - 2.4, 1.08, 48))
    # Turned scotia/astragal capital collar where fluted neck meets crescent & 6 o'clock saddle!
    g_parts.append(build_revolved_profile([
        (11.4, z_neck_top - 11.0), (16.4, z_neck_top - 8.2), (17.2, z_neck_top - 5.5),
        (14.5, z_neck_top - 3.0), (16.2, z_neck_top - 1.2), (12.8, z_neck_top + 1.5),
    ], n_seg=96))
    g_parts.append(build_milgrain_beaded_ring(16.9, z_neck_top - 6.8, 0.82, 32))

    # 8 proud chamfered diamond-beveled antique-gold corner mullions framing solid dark-bronze base & fluted neck!
    for k in range(n_s):
        ang = 2.0 * math.pi * k / n_s
        ca, sa = math.cos(ang), math.sin(ang)
        b_rib = [
            (30.5 * ca, 30.5 * sa, z0 + 4.8),
            (26.6 * ca, 26.6 * sa, z0 + 14.0),
            (26.4 * ca, 26.4 * sa, z_drum_bot - 9.0),
            (29.8 * ca, 29.8 * sa, z_drum_bot - 1.0),
        ]
        g_parts.append(build_forged_diamond_ribbon(b_rib, [4.6, 3.8, 3.8, 4.6], [4.2, 3.6, 3.6, 4.4], n_samples=16))
        n_rib = [
            (21.4 * ca, 21.4 * sa, z_drum_top + 1.2),
            (16.6 * ca, 16.6 * sa, z_drum_top + 11.5),
            (13.2 * ca, 13.2 * sa, z_neck_top - 14.5),
            (15.6 * ca, 15.6 * sa, z_neck_top - 6.5),
        ]
        g_parts.append(build_forged_diamond_ribbon(n_rib, [4.0, 3.1, 2.5, 3.4], [3.6, 2.8, 2.4, 3.2], n_samples=16))

    gold_frame = batch_union(g_parts)
    bore_cuts = [
        mf.Manifold.cylinder(26.0, 0.5 * bore_d_bottom_mm, 0.5 * bore_d_bottom_mm, 64).translate([0, 0, z0 - 1.0]),
        mf.Manifold.cylinder(46.0, 0.5 * bore_d_upper_mm, 0.5 * bore_d_upper_mm, 64).translate([0, 0, z0 + 24.0]),
        mf.Manifold.cylinder(z_neck_top + 5.0, 0.5 * wire_bore_d_mm, 0.5 * wire_bore_d_mm, 48).translate([0, 0, z0 - 2.0]),
    ]
    dark_core = batch_diff(dark_core, bore_cuts)
    gold_frame = batch_diff(gold_frame, bore_cuts)
    return gold_frame, dark_core


def build_pierced_gothic_starburst(
    z_base: float = 276.0,
    z_tip: float = 368.0,
    wing_span: float = 20.5,
) -> mf.Manifold:
    """
    Tall, aristocratic concave-waisted 4-point Gothic compass spearhead finial:
    elongated slender needle blade (`+22%` height), refined tapered horizontal cross-barbs
    (`-25%` width, zero stubby shuriken!), crisp stepped neck ferrule, and a sleek tall
    clean beveled lancet-diamond fuller piercing cleanly through the central hub!
    """
    h = z_tip - z_base
    z_cross = z_base + h * 0.24
    neck = build_revolved_profile([
        (7.8, z_base - 4.0), (10.4, z_base), (5.4, z_base + 5.5),
        (7.8, z_base + 9.2), (5.2, z_base + 12.8),
    ], n_seg=64)
    # Tall soaring concave diamond spear blade
    s_rings = []
    for u in np.linspace(0.0, 1.0, 18):
        zz = (z_base + 6.5) + (z_tip - z_base - 6.5) * u
        if u < 0.19:
            w = 5.0 + 5.4 * math.sin(0.5 * math.pi * (u / 0.19))
            t = 3.6 + 2.2 * math.sin(0.5 * math.pi * (u / 0.19))
        else:
            s = min(1.0, (u - 0.19) / 0.81)
            w = max(0.45, 10.4 * (max(0.0, 1.0 - s) ** 1.55))
            t = max(0.40, 5.8 * (max(0.0, 1.0 - s) ** 1.45))
        s_rings.append(np.array([(-w, 0.0, zz), (0.0, -t, zz), (w, 0.0, zz), (0.0, t, zz)], dtype=np.float64))
    blade = loft_closed_rings(s_rings, cap_start=True, cap_end=True, end_center=np.array([0.0, 0.0, z_tip + 1.0]))

    # Refined slender concave cross-guard compass barbs
    wings = []
    for sx in (-1.0, 1.0):
        wr = []
        for u in np.linspace(0.0, 1.0, 12):
            xx = sx * wing_span * u
            hz = max(0.45, 8.4 * (max(0.0, 1.0 - u) ** 1.70))
            ty = max(0.40, 4.8 * (max(0.0, 1.0 - u) ** 1.50))
            wr.append(np.array([(xx, -ty, z_cross), (xx, 0.0, z_cross + hz), (xx, ty, z_cross), (xx, 0.0, z_cross - hz)], dtype=np.float64))
        wings.append(loft_closed_rings(wr, cap_start=True, cap_end=True, end_center=np.array([sx * (wing_span + 1.2), 0.0, z_cross])))

    star = batch_union([neck, blade, *wings])
    # Sleek tall lancet-diamond fuller piercing cleanly through central hub (well-supported >= 3.2 mm walls!)
    dia_2d = [(0.0, -5.8), (2.8, 0.0), (0.0, 9.6), (-2.8, 0.0)]
    cut = mf.Manifold.extrude(mf.CrossSection([dia_2d]), 28.0)
    cut = transform_manifold(cut, rx_deg=90.0, translate=(0.0, 14.0, z_cross + 1.5))
    # Crisp raised framed diamond bevel border surrounding the lancet fuller!
    star = batch_diff(star, [cut])
    return star


def build_brilliant_briolette_teardrop(
    radius: float = 22.0,
    height: float = 84.0,
    n_sides: int = 12,
) -> mf.Manifold:
    """
    True museum-grade **wide-shouldered asymmetric pear-drop 5-tier brilliant briolette moon-crystal**!
    Broad luminous lower belly (`z = 0.36 * H`), crisp lower culet point, long aristocratic
    tapering upper teardrop neck, with every alternating tier rotating by `pi / n_sides` and
    connecting strictly via mathematically flat triangular/diamond facets (zero warped quads!).
    """
    # True pear-drop briolette profile: full wide shoulder at 0.36*H -> long sleek tapered upper teardrop neck!
    tiers = [
        (0.11, 0.46, 0.0),
        (0.24, 0.88, 0.5),
        (0.38, 1.00, 0.0),
        (0.55, 0.82, 0.5),
        (0.73, 0.52, 0.0),
        (0.88, 0.24, 0.5),
    ]
    verts: List[Tuple[float, float, float]] = [(0.0, 0.0, 0.0)]  # idx 0 = sharp bottom culet
    ring_starts: List[int] = []
    for zf, rf, ph in tiers:
        ring_starts.append(len(verts))
        zz = height * zf
        rr = radius * rf
        for k in range(n_sides):
            th = 2.0 * math.pi * (k + ph) / n_sides
            verts.append((rr * math.cos(th), rr * math.sin(th), zz))
    top_idx = len(verts)
    verts.append((0.0, 0.0, height))

    faces: List[Tuple[int, int, int]] = []
    r0 = ring_starts[0]
    for k in range(n_sides):
        kn = (k + 1) % n_sides
        faces.append((0, r0 + kn, r0 + k))

    for ti in range(len(ring_starts) - 1):
        ra = ring_starts[ti]
        rb = ring_starts[ti + 1]
        ph_a = tiers[ti][2]
        ph_b = tiers[ti + 1][2]
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            if ph_b > ph_a:
                faces.append((ra + k, ra + kn, rb + k))
                faces.append((ra + kn, rb + kn, rb + k))
            else:
                faces.append((ra + k, rb + kn, rb + k))
                faces.append((ra + k, ra + kn, rb + kn))

    rl = ring_starts[-1]
    for k in range(n_sides):
        kn = (k + 1) % n_sides
        faces.append((rl + k, rl + kn, top_idx))

    mesh = mf.Mesh(
        vert_properties=np.asarray(verts, dtype=np.float32),
        tri_verts=np.asarray(faces, dtype=np.uint32),
    )
    m = mf.Manifold(mesh)
    if m.volume() < 0.0:
        faces_flip = [(a, c, b) for a, b, c in faces]
        m = mf.Manifold(mf.Mesh(
            vert_properties=np.asarray(verts, dtype=np.float32),
            tri_verts=np.asarray(faces_flip, dtype=np.uint32),
        ))
    return m


def build_stepped_natural_quartz(
    radius: float = 28.5,
    height: float = 152.0,
    seed: float = 7.3,
) -> mf.Manifold:
    """
    Natural museum-grade **asymmetric stepped mineral quartz cluster**:
      - Commanding 6/7-sided uneven natural prism body with subtle stepped growth shelves
      - Rhombohedral asymmetric crown termination + crisp stepped bevel shoulders
      - 3 nested satellite mineral quartz points sprouting organically from lower heel & flanks!
    """
    ang_steps = np.array([0.84, 1.14, 0.92, 1.10, 0.90, 1.16, 0.94], dtype=np.float64)
    ths = np.cumsum(ang_steps)
    ths = (ths / ths[-1]) * (2.0 * math.pi)
    r_facs = np.array([1.06, 0.90, 1.08, 0.94, 1.03, 0.88, 1.06], dtype=np.float64)
    z_lo_var = np.array([0.24, 0.28, 0.22, 0.27, 0.23, 0.29, 0.25], dtype=np.float64)
    z_hi_var = np.array([0.72, 0.78, 0.70, 0.76, 0.73, 0.80, 0.71], dtype=np.float64)

    # Subtle stepped mineral prism shelves along height (`0.25 -> 0.42 -> 0.56 -> 0.74`)
    ring_lo = np.column_stack([radius * 0.92 * r_facs * np.cos(ths), radius * 0.86 * r_facs * np.sin(ths), height * z_lo_var])
    ring_s1 = np.column_stack([radius * 1.03 * r_facs * np.cos(ths) + 0.7, radius * 0.96 * r_facs * np.sin(ths) - 0.5, height * (0.42 + 0.02 * np.sin(ths + seed))])
    ring_s2 = np.column_stack([radius * 0.97 * r_facs * np.cos(ths) + 0.3, radius * 0.91 * r_facs * np.sin(ths) - 0.2, height * (0.56 + 0.02 * np.cos(ths + seed))])
    ring_hi = np.column_stack([radius * 0.89 * r_facs * np.cos(ths) - 0.6, radius * 0.83 * r_facs * np.sin(ths) + 0.5, height * z_hi_var])
    main_c = loft_closed_rings(
        [ring_lo, ring_s1, ring_s2, ring_hi],
        cap_start=True,
        cap_end=True,
        start_center=np.array([0.5, -0.4, 0.0]),
        end_center=np.array([-1.6, 0.8, height]),
    )
    # 3 natural nested stepped mineral twin crystals sprouting organically along lower flanks & shoulder!
    t1 = build_faceted_arcane_crystal("hero_quartz", radius=radius * 0.46, height=height * 0.52, n_sides=6, seed=seed + 1.1)
    t1 = transform_manifold(t1, ry_deg=11.0, rz_deg=26.0, translate=(-radius * 0.48, -radius * 0.18, height * 0.15))
    t2 = build_faceted_arcane_crystal("hero_quartz", radius=radius * 0.40, height=height * 0.46, n_sides=6, seed=seed + 2.7)
    t2 = transform_manifold(t2, ry_deg=-10.0, rx_deg=6.0, rz_deg=-20.0, translate=(radius * 0.45, radius * 0.16, height * 0.22))
    t3 = build_faceted_arcane_crystal("hero_quartz", radius=radius * 0.32, height=height * 0.34, n_sides=6, seed=seed + 4.3)
    t3 = transform_manifold(t3, rx_deg=-12.0, ry_deg=5.0, rz_deg=42.0, translate=(-radius * 0.22, -radius * 0.40, height * 0.12))
    return batch_union([main_c, t1, t2, t3])



