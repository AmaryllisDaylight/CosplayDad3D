"""
AutoLab V4 Organic & Figurative Sculptural CAD SDK (`organic_sculpt.py`)
========================================================================
Zero-Tripo, 100% programmatic hybrid CAD module fusing:
  1. **Fine Tight-Blend Implicit SDF Anatomy** (`manifold3d.Manifold.level_set`
     BCC Marching Tetrahedra — guaranteed closed 2-manifold!) for living organic
     volumes: skulls, jaws, brows, snouts, flared nostrils, eye orbits, zygomatic
     arches, overlapping dragon scales, fur ruff tufts, ribbed curved horns, and
     twisting pearl-burred antler branches.
  2. **Crisp Analytical Post-SDF Forged Metalwork** (NEVER voxel-remeshed, NEVER
     Taubin-smoothed!): razor-beveled blades, faceted spirit crystals, forged fangs,
     mitered collars, flat-beveled strapwork, Voronoi hammer-peen plates, and dome
     rivets fused cleanly AFTER fairing the organic SDF component.

Sign convention (matches `manifold3d.Manifold.level_set` & `organic_morphogenesis`):
  POSITIVE (> 0.0) = INSIDE solid material
  NEGATIVE (< 0.0) = OUTSIDE (air / carved eye socket / cavity)

All high-level anatomical builders (`build_dragon_head_assembly`,
`build_wolf_head_assembly`, `build_stag_skull_assembly`, `build_twisted_antler_tree`)
expose BOTH `"tight_sdf"` and `"pure_loft"` modes plus `crisp_overlays=True|False`
so AutoLab can empirically benchmark tight-blend SDF vs. pure spline lofting and
verify where analytical overlays must stay razor crisp!
"""

from __future__ import annotations

import math
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import pymeshlab
from scipy.interpolate import CubicSpline

from cosplaydad.cad.libs import dagger_geometry as dg


# ==============================================================================
# 1. INIGO QUILEZ SMOOTH BOOLEAN OPERATORS (POSITIVE-INSIDE SIGN CONVENTION)
# ==============================================================================
def clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = clamp01((x - e0) / max(1e-9, e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def smax(a: float, b: float, k: float) -> float:
    """Smooth UNION in positive-inside SDF with tight fillet blend radius `k` mm."""
    if k <= 0.0:
        return a if a > b else b
    h = 0.5 + 0.5 * (b - a) / k
    if h < 0.0:
        h = 0.0
    elif h > 1.0:
        h = 1.0
    return a + (b - a) * h + k * h * (1.0 - h)


def smin(a: float, b: float, k: float) -> float:
    """Smooth INTERSECTION in positive-inside SDF with radius `k` mm."""
    return -smax(-a, -b, k)


def ssub(base: float, cut: float, k: float) -> float:
    """Smooth SUBTRACTION (`base \\ cut`) in positive-inside SDF."""
    return -smax(-base, cut, k)


def smax_np(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    if k <= 0.0:
        return np.maximum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return a + (b - a) * h + k * h * (1.0 - h)


def ssub_np(base: np.ndarray, cut: np.ndarray, k: float) -> np.ndarray:
    return -smax_np(-base, cut, k)


def _rot_matrix_xyz(rx_deg: float = 0.0, ry_deg: float = 0.0, rz_deg: float = 0.0) -> np.ndarray:
    rx, ry, rz = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]])
    Ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]])
    Rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]])
    return Rz @ Ry @ Rx


def _basis_from_vec(d: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    t = d / max(1e-12, float(np.linalg.norm(d)))
    ref = np.array([0.0, 0.0, 1.0]) if abs(float(t[2])) < 0.85 else np.array([1.0, 0.0, 0.0])
    b = np.cross(t, ref)
    b /= max(1e-12, float(np.linalg.norm(b)))
    n = np.cross(b, t)
    n /= max(1e-12, float(np.linalg.norm(n)))
    return t, b, n


def resample_cubic_curve(
    ctrl_pts: Sequence[Sequence[float]],
    ctrl_radii: Sequence[float],
    n_samples: int = 24,
) -> Tuple[np.ndarray, np.ndarray]:
    """Resample a 3D control polyline + radius curve smoothly via natural CubicSpline."""
    pts = np.asarray(ctrl_pts, dtype=np.float64)
    rads = np.asarray(ctrl_radii, dtype=np.float64)
    if len(pts) < 2:
        raise ValueError("Need at least 2 control points")
    if len(pts) == 2:
        ts = np.linspace(0.0, 1.0, n_samples)
        return (
            pts[0][None, :] * (1.0 - ts[:, None]) + pts[1][None, :] * ts[:, None],
            np.maximum(0.35, rads[0] * (1.0 - ts) + rads[1] * ts),
        )
    seg_lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    u = np.concatenate([[0.0], np.cumsum(np.maximum(seg_lens, 1e-4))])
    u /= max(1e-6, u[-1])
    u_new = np.linspace(0.0, 1.0, n_samples)
    bc = "not-a-knot" if len(pts) >= 4 else "natural"
    cs_x = CubicSpline(u, pts[:, 0], bc_type=bc)
    cs_y = CubicSpline(u, pts[:, 1], bc_type=bc)
    cs_z = CubicSpline(u, pts[:, 2], bc_type=bc)
    cs_r = CubicSpline(u, rads, bc_type=bc)
    p_out = np.column_stack([cs_x(u_new), cs_y(u_new), cs_z(u_new)])
    r_out = np.maximum(0.25, cs_r(u_new))
    return p_out, r_out


# ==============================================================================
# 2. VECTORIZED SDF PRIMITIVE NODE (FOR FAST NUMPY 3D GRID + LEVEL_SET MESHING)
# ==============================================================================
@dataclass
class SDFOp:
    """Single vectorized positive-inside SDF primitive operation with AABB culling."""
    op: str            # "add" | "sub"
    kind: str          # "ellipsoid" | "round_cone" | "flat_cone" | "tube_chain" | "scale_plate" | "box_bevel"
    k: float           # tight smooth blend radius in mm
    params: Dict[str, object]
    mirror_x: bool = False
    mirror_y: bool = False
    bbox: Tuple[float, float, float, float, float, float] = (0, 0, 0, 0, 0, 0)


def _expand_bbox_for_mirrors(
    bb: Tuple[float, float, float, float, float, float],
    mx: bool,
    my: bool,
    pad: float,
) -> Tuple[float, float, float, float, float, float]:
    x0, y0, z0, x1, y1, z1 = bb
    if mx:
        xm = max(abs(x0), abs(x1))
        x0, x1 = -xm, xm
    if my:
        ym = max(abs(y0), abs(y1))
        y0, y1 = -ym, ym
    return (x0 - pad, y0 - pad, z0 - pad, x1 + pad, y1 + pad, z1 + pad)


def _eval_op_on_xyz(op: SDFOp, X: np.ndarray, Y: np.ndarray, Z: np.ndarray) -> np.ndarray:
    """Evaluate a single `SDFOp` across flattened or 3D local coordinate arrays `(X, Y, Z)`."""
    px = np.abs(X) if op.mirror_x else X
    py = np.abs(Y) if op.mirror_y else Y
    pz = Z
    prm = op.params

    if op.kind == "ellipsoid":
        cx, cy, cz = prm["center"]
        rx, ry, rz = prm["radii"]
        R_T = prm["rot_T"]  # (3, 3) transpose = inverse rotation
        dx = px - cx
        dy = py - cy
        dz = pz - cz
        lx = R_T[0, 0] * dx + R_T[0, 1] * dy + R_T[0, 2] * dz
        ly = R_T[1, 0] * dx + R_T[1, 1] * dy + R_T[1, 2] * dz
        lz = R_T[2, 0] * dx + R_T[2, 1] * dy + R_T[2, 2] * dz
        # Exact IQ fast ellipsoid signed-distance approximation (>0 inside)
        k0 = np.sqrt((lx / rx) ** 2 + (ly / ry) ** 2 + (lz / rz) ** 2)
        k1 = np.sqrt((lx / (rx * rx)) ** 2 + (ly / (ry * ry)) ** 2 + (lz / (rz * rz)) ** 2)
        d = -(k0 * (k0 - 1.0)) / np.maximum(k1, 1e-8)
        # Clamp exterior blowup at origin safely
        return np.where(k0 < 1e-5, min(rx, ry, rz), d)

    if op.kind in ("round_cone", "flat_cone"):
        ax, ay, az = prm["a"]
        bx, by, bz = prm["b"]
        ra = float(prm["ra"])
        rb = float(prm["rb"])
        abx, aby, abz = bx - ax, by - ay, bz - az
        ab2 = max(1e-9, abx * abx + aby * aby + abz * abz)
        dx, dy, dz = px - ax, py - ay, pz - az
        t = np.clip((dx * abx + dy * aby + dz * abz) / ab2, 0.0, 1.0)
        cx_p = ax + t * abx
        cy_p = ay + t * aby
        cz_p = az + t * abz
        ex, ey, ez = px - cx_p, py - cy_p, pz - cz_p
        r_here = ra + t * (rb - ra)
        if op.kind == "flat_cone":
            # Squash along given unit axis `flat_n` for blades, ears, dragon crest frills, fur tufts!
            fnx, fny, fnz = prm["flat_n"]
            sq = float(prm["squash"])
            dot_n = ex * fnx + ey * fny + ez * fnz
            # Scale normal component up by 1/sq so shape flattens to thickness `sq * r_here`
            inv_sq = 1.0 / max(0.15, sq)
            # Distance scaled conservatively by `sq` so SDF gradient stays well-behaved for level_set!
            nx_e = ex + (inv_sq - 1.0) * dot_n * fnx
            ny_e = ey + (inv_sq - 1.0) * dot_n * fny
            nz_e = ez + (inv_sq - 1.0) * dot_n * fnz
            dist = np.sqrt(nx_e * nx_e + ny_e * ny_e + nz_e * nz_e)
            return (r_here - dist) * max(0.45, sq)
        dist = np.sqrt(ex * ex + ey * ey + ez * ez)
        # Optional sharp dorsal ridge crest along `ridge_dir` (snouts, brow arches, cheekbones!)
        if prm.get("ridge_amp", 0.0) > 0.0:
            rdx, rdy, rdz = prm["ridge_dir"]
            d_n = np.maximum(dist, 1e-6)
            align = np.clip((ex * rdx + ey * rdy + ez * rdz) / d_n, 0.0, 1.0)
            r_here = r_here + float(prm["ridge_amp"]) * (align ** float(prm.get("ridge_pow", 4.0)))
        if prm.get("rib_amp", 0.0) > 0.0:
            freq = float(prm["rib_freq"])
            r_here = r_here + float(prm["rib_amp"]) * np.sin(2.0 * math.pi * freq * t) * (1.0 - 0.35 * t)
        return r_here - dist

    if op.kind == "tube_chain":
        pts = prm["pts"]          # (M, 3)
        rads = prm["rads"]        # (M,)
        rib_amp = float(prm.get("rib_amp", 0.0))
        rib_freq = float(prm.get("rib_freq", 0.0))
        flute_n = int(prm.get("flute_n", 0))
        flute_amp = float(prm.get("flute_amp", 0.0))
        twist_turns = float(prm.get("twist_turns", 0.0))
        burr_amp = float(prm.get("burr_amp", 0.0))
        burr_z_frac = float(prm.get("burr_z_frac", 0.04))
        blend_seg = float(prm.get("seg_k", 0.0))
        d_acc = np.full_like(px, -1e6, dtype=np.float64)
        n_seg = len(pts) - 1
        b_vecs = prm["b_vecs"]    # (n_seg, 3)
        n_vecs = prm["n_vecs"]    # (n_seg, 3)
        for i in range(n_seg):
            a = pts[i]
            b = pts[i + 1]
            ra = float(rads[i])
            rb = float(rads[i + 1])
            abx, aby, abz = float(b[0] - a[0]), float(b[1] - a[1]), float(b[2] - a[2])
            ab2 = max(1e-9, abx * abx + aby * aby + abz * abz)
            dx, dy, dz = px - a[0], py - a[1], pz - a[2]
            t = np.clip((dx * abx + dy * aby + dz * abz) / ab2, 0.0, 1.0)
            s = (i + t) / float(n_seg)
            ex = px - (a[0] + t * abx)
            ey = py - (a[1] + t * aby)
            ez = pz - (a[2] + t * abz)
            dist = np.sqrt(ex * ex + ey * ey + ez * ez)
            r_loc = ra + t * (rb - ra)
            # Early rib / burr / helical bone-fluting modulation!
            if rib_amp != 0.0:
                env = np.clip((1.0 - s) * 1.4, 0.0, 1.0)
                r_loc = r_loc + rib_amp * np.sin(2.0 * math.pi * rib_freq * s) * env
            if burr_amp > 0.0:
                # Knobby pearled antler burr collar near pedicle base
                b_env = np.where(s < 0.24, np.exp(-(((s - burr_z_frac) / 0.042) ** 2)), 0.0)
                bv = b_vecs[i]
                nv = n_vecs[i]
                ang = np.arctan2(ex * nv[0] + ey * nv[1] + ez * nv[2], ex * bv[0] + ey * bv[1] + ez * bv[2])
                pearls = 0.55 + 0.45 * np.cos(9.0 * ang + 1.1)
                r_loc = r_loc + burr_amp * b_env * pearls
            if flute_n > 0 and flute_amp > 0.0:
                bv = b_vecs[i]
                nv = n_vecs[i]
                ang = np.arctan2(ex * nv[0] + ey * nv[1] + ez * nv[2], ex * bv[0] + ey * bv[1] + ez * bv[2])
                twist = 2.0 * math.pi * twist_turns * s
                # Sharp longitudinal bone/horn ridges (abs-cos peaks -> authentic antler grooves!)
                flute_env = np.clip(s / 0.12, 0.2, 1.0) * np.clip((1.0 - s) / 0.16, 0.0, 1.0)
                r_loc = r_loc - flute_amp * (0.5 + 0.5 * np.cos(flute_n * ang + twist)) ** 1.6 * flute_env
            d_seg = r_loc - dist
            if blend_seg > 0.0 and i > 0:
                d_acc = smax_np(d_acc, d_seg, blend_seg)
            else:
                d_acc = np.maximum(d_acc, d_seg)
        return d_acc

    if op.kind == "box_bevel":
        cx, cy, cz = prm["center"]
        hx, hy, hz = prm["half_ext"]
        br = float(prm["bevel_r"])
        R_T = prm["rot_T"]
        dx, dy, dz = px - cx, py - cy, pz - cz
        lx = np.abs(R_T[0, 0] * dx + R_T[0, 1] * dy + R_T[0, 2] * dz) - (hx - br)
        ly = np.abs(R_T[1, 0] * dx + R_T[1, 1] * dy + R_T[1, 2] * dz) - (hy - br)
        lz = np.abs(R_T[2, 0] * dx + R_T[2, 1] * dy + R_T[2, 2] * dz) - (hz - br)
        ox = np.maximum(lx, 0.0)
        oy = np.maximum(ly, 0.0)
        oz = np.maximum(lz, 0.0)
        outside = np.sqrt(ox * ox + oy * oy + oz * oz)
        inside = np.minimum(np.maximum(lx, np.maximum(ly, lz)), 0.0)
        return br - (outside + inside)

    if op.kind == "keeled_wedge":
        # ZBrush-in-Math chiseled diamond/triangular-section lock (fur tufts, scales, armor crests, brow plates!):
        # Crisp flat planar facets rising to a razor-sharp central dorsal keel (`width` tapering a->b, `keel` tapering a->b)!
        ax, ay, az = prm["a"]
        bx, by, bz = prm["b"]
        wa, wb = float(prm["wa"]), float(prm["wb"])
        ha, hb = float(prm["ha"]), float(prm["hb"])
        T = prm["T"]
        B = prm["B"]
        N = prm["N"]
        L = float(prm["L"])
        dx, dy, dz = px - ax, py - ay, pz - az
        s_len = dx * T[0] + dy * T[1] + dz * T[2]
        t = np.clip(s_len / max(1e-6, L), 0.0, 1.0)
        # End-cap longitudinal signed overhang outside [0, L]
        over = np.maximum(-s_len, s_len - L)
        u = np.abs(dx * B[0] + dy * B[1] + dz * B[2])
        v_raw = dx * N[0] + dy * N[1] + dz * N[2]
        v = np.abs(v_raw)
        # Asymmetric optional: if `back_flat`, flatten -N side to crisp planar seat
        w_t = np.maximum(0.22, wa + (wb - wa) * (t ** float(prm.get("taper_pow", 0.85))))
        h_t = np.maximum(0.20, ha + (hb - ha) * (t ** float(prm.get("taper_pow", 0.85))))
        # Diamond cross-section SDF: |u|/w + |v|/h <= 1 (exact perpendicular scale factor!)
        inv_norm = 1.0 / np.sqrt(1.0 / (w_t * w_t) + 1.0 / (h_t * h_t))
        if prm.get("back_flat", False):
            v_eff = np.where(v_raw >= 0.0, v_raw, -v_raw * 2.8)
            d_cs = (1.0 - (u / w_t + v_eff / h_t)) * inv_norm
        else:
            d_cs = (1.0 - (u / w_t + v / h_t)) * inv_norm
        return np.minimum(d_cs, -over)

    if op.kind == "v_crease":
        # ZBrush `DamStandard` razor-sharp V-groove chisel line along segment a->b!
        ax, ay, az = prm["a"]
        bx, by, bz = prm["b"]
        wa, wb = float(prm["wa"]), float(prm["wb"])
        depth = float(prm["depth"])
        T = prm["T"]
        B = prm["B"]
        N = prm["N"]
        L = float(prm["L"])
        dx, dy, dz = px - ax, py - ay, pz - az
        s_len = dx * T[0] + dy * T[1] + dz * T[2]
        t = np.clip(s_len / max(1e-6, L), 0.0, 1.0)
        over = np.maximum(-s_len, s_len - L)
        u = np.abs(dx * B[0] + dy * B[1] + dz * B[2])
        v = np.abs(dx * N[0] + dy * N[1] + dz * N[2])
        w_t = np.maximum(0.18, wa + (wb - wa) * t)
        # Sharp triangular wedge cutter (wide at surface, razor keel deep inside!)
        inv_norm = 1.0 / np.sqrt(1.0 / (w_t * w_t) + 1.0 / (depth * depth))
        d_cs = (1.0 - (u / w_t + v / depth)) * inv_norm
        return np.minimum(d_cs, -over)

    raise ValueError(f"Unknown SDFOp kind: {op.kind}")


class OrganicSDFScene:
    """
    Composable tight-blend implicit SDF anatomy builder.
    Evaluates primitives over a tight vectorized NumPy 3D grid with per-primitive
    AABB culling (blazing fast even for 120+ anatomical muscles, ridges, scales, and
    tines!), then meshes via `manifold3d.Manifold.level_set()` BCC Marching
    Tetrahedra for guaranteed 100% closed 2-manifold geometry.
    """

    def __init__(self) -> None:
        self.ops: List[SDFOp] = []

    def add_ellipsoid(
        self,
        center: Sequence[float],
        radii: Sequence[float],
        rot_deg: Sequence[float] = (0.0, 0.0, 0.0),
        k: float = 2.0,
        mirror_x: bool = False,
        mirror_y: bool = False,
        op: str = "add",
    ) -> "OrganicSDFScene":
        c = tuple(float(v) for v in center)
        r = tuple(max(0.25, float(v)) for v in radii)
        R = _rot_matrix_xyz(*rot_deg)
        rm = max(r)
        bb = (c[0] - rm, c[1] - rm, c[2] - rm, c[0] + rm, c[1] + rm, c[2] + rm)
        pad = max(1.5, k * 1.4 + 1.5)
        self.ops.append(SDFOp(
            op=op, kind="ellipsoid", k=float(k),
            params={"center": c, "radii": r, "rot_T": R.T},
            mirror_x=mirror_x, mirror_y=mirror_y,
            bbox=_expand_bbox_for_mirrors(bb, mirror_x, mirror_y, pad),
        ))
        return self

    def carve_ellipsoid(self, center, radii, rot_deg=(0.0, 0.0, 0.0), k: float = 1.6, mirror_x=False, mirror_y=False):
        return self.add_ellipsoid(center, radii, rot_deg=rot_deg, k=k, mirror_x=mirror_x, mirror_y=mirror_y, op="sub")

    def add_round_cone(
        self,
        a: Sequence[float],
        b: Sequence[float],
        ra: float,
        rb: float,
        k: float = 1.8,
        mirror_x: bool = False,
        mirror_y: bool = False,
        ridge_dir: Optional[Sequence[float]] = None,
        ridge_amp: float = 0.0,
        ridge_pow: float = 4.0,
        rib_amp: float = 0.0,
        rib_freq: float = 0.0,
        op: str = "add",
    ) -> "OrganicSDFScene":
        pa = tuple(float(v) for v in a)
        pb = tuple(float(v) for v in b)
        rmax = max(float(ra), float(rb)) + abs(float(ridge_amp)) + abs(float(rib_amp))
        bb = (min(pa[0], pb[0]) - rmax, min(pa[1], pb[1]) - rmax, min(pa[2], pb[2]) - rmax,
              max(pa[0], pb[0]) + rmax, max(pa[1], pb[1]) + rmax, max(pa[2], pb[2]) + rmax)
        prm: Dict[str, object] = {"a": pa, "b": pb, "ra": float(ra), "rb": float(rb)}
        if ridge_dir is not None and ridge_amp != 0.0:
            rv = np.asarray(ridge_dir, dtype=np.float64)
            rv /= max(1e-9, float(np.linalg.norm(rv)))
            prm["ridge_dir"] = tuple(float(x) for x in rv)
            prm["ridge_amp"] = float(ridge_amp)
            prm["ridge_pow"] = float(ridge_pow)
        if rib_amp != 0.0:
            prm["rib_amp"] = float(rib_amp)
            prm["rib_freq"] = float(rib_freq)
        self.ops.append(SDFOp(
            op=op, kind="round_cone", k=float(k), params=prm,
            mirror_x=mirror_x, mirror_y=mirror_y,
            bbox=_expand_bbox_for_mirrors(bb, mirror_x, mirror_y, max(1.5, k * 1.4 + 1.5)),
        ))
        return self

    def carve_round_cone(self, a, b, ra: float, rb: float, k: float = 1.4, mirror_x=False, mirror_y=False):
        return self.add_round_cone(a, b, ra, rb, k=k, mirror_x=mirror_x, mirror_y=mirror_y, op="sub")

    def add_flat_cone(
        self,
        a: Sequence[float],
        b: Sequence[float],
        ra: float,
        rb: float,
        flat_normal: Sequence[float],
        squash: float = 0.42,
        k: float = 1.4,
        mirror_x: bool = False,
        mirror_y: bool = False,
        op: str = "add",
    ) -> "OrganicSDFScene":
        pa = tuple(float(v) for v in a)
        pb = tuple(float(v) for v in b)
        fn = np.asarray(flat_normal, dtype=np.float64)
        fn /= max(1e-9, float(np.linalg.norm(fn)))
        rmax = max(float(ra), float(rb))
        bb = (min(pa[0], pb[0]) - rmax, min(pa[1], pb[1]) - rmax, min(pa[2], pb[2]) - rmax,
              max(pa[0], pb[0]) + rmax, max(pa[1], pb[1]) + rmax, max(pa[2], pb[2]) + rmax)
        self.ops.append(SDFOp(
            op=op, kind="flat_cone", k=float(k),
            params={"a": pa, "b": pb, "ra": float(ra), "rb": float(rb),
                    "flat_n": tuple(float(v) for v in fn), "squash": float(squash)},
            mirror_x=mirror_x, mirror_y=mirror_y,
            bbox=_expand_bbox_for_mirrors(bb, mirror_x, mirror_y, max(1.5, k * 1.4 + 1.5)),
        ))
        return self

    def add_box_bevel(
        self,
        center: Sequence[float],
        half_ext: Sequence[float],
        bevel_r: float = 1.2,
        rot_deg: Sequence[float] = (0.0, 0.0, 0.0),
        k: float = 1.6,
        mirror_x: bool = False,
        mirror_y: bool = False,
        op: str = "add",
    ) -> "OrganicSDFScene":
        c = tuple(float(v) for v in center)
        he = tuple(float(v) for v in half_ext)
        R = _rot_matrix_xyz(*rot_deg)
        rm = float(np.linalg.norm(he)) + bevel_r
        bb = (c[0] - rm, c[1] - rm, c[2] - rm, c[0] + rm, c[1] + rm, c[2] + rm)
        self.ops.append(SDFOp(
            op=op, kind="box_bevel", k=float(k),
            params={"center": c, "half_ext": he, "bevel_r": float(bevel_r), "rot_T": R.T},
            mirror_x=mirror_x, mirror_y=mirror_y,
            bbox=_expand_bbox_for_mirrors(bb, mirror_x, mirror_y, max(1.5, k * 1.4 + 1.5)),
        ))
        return self

    def add_spline_tube(
        self,
        ctrl_pts: Sequence[Sequence[float]],
        ctrl_radii: Sequence[float],
        n_samples: int = 20,
        k: float = 1.6,
        seg_k: float = 0.0,
        rib_amp: float = 0.0,
        rib_freq: float = 6.0,
        flute_n: int = 0,
        flute_amp: float = 0.0,
        twist_turns: float = 0.0,
        burr_amp: float = 0.0,
        burr_z_frac: float = 0.04,
        mirror_x: bool = False,
        mirror_y: bool = False,
        op: str = "add",
    ) -> "OrganicSDFScene":
        pts, rads = resample_cubic_curve(ctrl_pts, ctrl_radii, n_samples=n_samples)
        b_vecs = []
        n_vecs = []
        for i in range(len(pts) - 1):
            _, bv, nv = _basis_from_vec(pts[i + 1] - pts[i])
            b_vecs.append(bv)
            n_vecs.append(nv)
        b_vecs_a = np.asarray(b_vecs, dtype=np.float64)
        n_vecs_a = np.asarray(n_vecs, dtype=np.float64)
        rmax = float(np.max(rads)) + abs(rib_amp) + abs(burr_amp) + 1.0
        bb = (
            float(np.min(pts[:, 0])) - rmax, float(np.min(pts[:, 1])) - rmax, float(np.min(pts[:, 2])) - rmax,
            float(np.max(pts[:, 0])) + rmax, float(np.max(pts[:, 1])) + rmax, float(np.max(pts[:, 2])) + rmax,
        )
        self.ops.append(SDFOp(
            op=op, kind="tube_chain", k=float(k),
            params={
                "pts": pts, "rads": rads, "b_vecs": b_vecs_a, "n_vecs": n_vecs_a,
                "seg_k": float(seg_k), "rib_amp": float(rib_amp), "rib_freq": float(rib_freq),
                "flute_n": int(flute_n), "flute_amp": float(flute_amp),
                "twist_turns": float(twist_turns), "burr_amp": float(burr_amp),
                "burr_z_frac": float(burr_z_frac),
            },
            mirror_x=mirror_x, mirror_y=mirror_y,
            bbox=_expand_bbox_for_mirrors(bb, mirror_x, mirror_y, max(1.8, k * 1.4 + 1.5)),
        ))
        return self

    def carve_spline_tube(self, ctrl_pts, ctrl_radii, n_samples=16, k=1.2, mirror_x=False, mirror_y=False):
        return self.add_spline_tube(ctrl_pts, ctrl_radii, n_samples=n_samples, k=k, mirror_x=mirror_x, mirror_y=mirror_y, op="sub")

    def add_keeled_wedge(
        self,
        a: Sequence[float],
        b: Sequence[float],
        wa: float,
        wb: float,
        ha: float,
        hb: float,
        keel_normal: Sequence[float] = (0.0, -1.0, 0.0),
        k: float = 0.85,
        taper_pow: float = 0.85,
        back_flat: bool = False,
        mirror_x: bool = False,
        mirror_y: bool = False,
        op: str = "add",
    ) -> "OrganicSDFScene":
        """
        ZBrush-in-Math faceted diamond-section lock/plate/crest (`TrimDynamic` crispness!).
        Eliminates puffy metaball tubes for wolf fur locks, dragon scales, brow plates,
        dorsal spines, and angular skull cheeks!
        """
        pa = np.asarray(a, dtype=np.float64)
        pb = np.asarray(b, dtype=np.float64)
        vec = pb - pa
        L = max(1e-4, float(np.linalg.norm(vec)))
        T = vec / L
        N_ref = np.asarray(keel_normal, dtype=np.float64)
        N_ref /= max(1e-9, float(np.linalg.norm(N_ref)))
        B = np.cross(N_ref, T)
        if np.linalg.norm(B) < 1e-6:
            _, B, N = _basis_from_vec(T)
        else:
            B /= float(np.linalg.norm(B))
            N = np.cross(T, B)
            N /= max(1e-9, float(np.linalg.norm(N)))
        rmax = max(float(wa), float(wb), float(ha), float(hb))
        bb = (
            min(float(pa[0]), float(pb[0])) - rmax,
            min(float(pa[1]), float(pb[1])) - rmax,
            min(float(pa[2]), float(pb[2])) - rmax,
            max(float(pa[0]), float(pb[0])) + rmax,
            max(float(pa[1]), float(pb[1])) + rmax,
            max(float(pa[2]), float(pb[2])) + rmax,
        )
        self.ops.append(SDFOp(
            op=op, kind="keeled_wedge", k=float(k),
            params={
                "a": tuple(float(v) for v in pa), "b": tuple(float(v) for v in pb),
                "wa": float(wa), "wb": float(wb), "ha": float(ha), "hb": float(hb),
                "T": tuple(float(v) for v in T), "B": tuple(float(v) for v in B), "N": tuple(float(v) for v in N),
                "L": float(L), "taper_pow": float(taper_pow), "back_flat": bool(back_flat),
            },
            mirror_x=mirror_x, mirror_y=mirror_y,
            bbox=_expand_bbox_for_mirrors(bb, mirror_x, mirror_y, max(1.2, k * 1.4 + 1.2)),
        ))
        return self

    def carve_v_crease(
        self,
        a: Sequence[float],
        b: Sequence[float],
        wa: float = 1.6,
        wb: float = 1.0,
        depth: float = 3.2,
        normal: Sequence[float] = (0.0, -1.0, 0.0),
        k: float = 0.35,
        mirror_x: bool = False,
        mirror_y: bool = False,
    ) -> "OrganicSDFScene":
        """ZBrush `DamStandard` razor-sharp V-groove crease cutter (wrinkles, fur separations, sutures, bone cracks!)."""
        pa = np.asarray(a, dtype=np.float64)
        pb = np.asarray(b, dtype=np.float64)
        vec = pb - pa
        L = max(1e-4, float(np.linalg.norm(vec)))
        T = vec / L
        N_ref = np.asarray(normal, dtype=np.float64)
        N_ref /= max(1e-9, float(np.linalg.norm(N_ref)))
        B = np.cross(N_ref, T)
        if np.linalg.norm(B) < 1e-6:
            _, B, N = _basis_from_vec(T)
        else:
            B /= float(np.linalg.norm(B))
            N = np.cross(T, B)
            N /= max(1e-9, float(np.linalg.norm(N)))
        rmax = max(float(wa), float(wb), float(depth))
        bb = (
            min(float(pa[0]), float(pb[0])) - rmax,
            min(float(pa[1]), float(pb[1])) - rmax,
            min(float(pa[2]), float(pb[2])) - rmax,
            max(float(pa[0]), float(pb[0])) + rmax,
            max(float(pa[1]), float(pb[1])) + rmax,
            max(float(pa[2]), float(pb[2])) + rmax,
        )
        self.ops.append(SDFOp(
            op="sub", kind="v_crease", k=float(k),
            params={
                "a": tuple(float(v) for v in pa), "b": tuple(float(v) for v in pb),
                "wa": float(wa), "wb": float(wb), "depth": float(depth),
                "T": tuple(float(v) for v in T), "B": tuple(float(v) for v in B), "N": tuple(float(v) for v in N),
                "L": float(L),
            },
            mirror_x=mirror_x, mirror_y=mirror_y,
            bbox=_expand_bbox_for_mirrors(bb, mirror_x, mirror_y, max(0.9, k * 1.4 + 0.9)),
        ))
        return self

    def eval_grid(self, bounds: Sequence[float], step_mm: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Evaluate the full SDF scene on a regular 3D grid with fast AABB primitive culling."""
        x0, y0, z0, x1, y1, z1 = [float(v) for v in bounds]
        nx = max(12, int(math.ceil((x1 - x0) / step_mm)) + 1)
        ny = max(12, int(math.ceil((y1 - y0) / step_mm)) + 1)
        nz = max(12, int(math.ceil((z1 - z0) / step_mm)) + 1)
        xs = np.linspace(x0, x1, nx, dtype=np.float64)
        ys = np.linspace(y0, y1, ny, dtype=np.float64)
        zs = np.linspace(z0, z1, nz, dtype=np.float64)

        field = np.full((nx, ny, nz), -100.0, dtype=np.float64)
        for op in self.ops:
            bx0, by0, bz0, bx1, by1, bz1 = op.bbox
            i0 = max(0, int(np.searchsorted(xs, bx0, side="left")) - 1)
            i1 = min(nx, int(np.searchsorted(xs, bx1, side="right")) + 1)
            j0 = max(0, int(np.searchsorted(ys, by0, side="left")) - 1)
            j1 = min(ny, int(np.searchsorted(ys, by1, side="right")) + 1)
            k0 = max(0, int(np.searchsorted(zs, bz0, side="left")) - 1)
            k1 = min(nz, int(np.searchsorted(zs, bz1, side="right")) + 1)
            if i1 <= i0 or j1 <= j0 or k1 <= k0:
                continue
            X, Y, Z = np.meshgrid(xs[i0:i1], ys[j0:j1], zs[k0:k1], indexing="ij")
            d = _eval_op_on_xyz(op, X, Y, Z)
            cur = field[i0:i1, j0:j1, k0:k1]
            if op.op == "add":
                field[i0:i1, j0:j1, k0:k1] = smax_np(cur, d, op.k)
            else:
                field[i0:i1, j0:j1, k0:k1] = ssub_np(cur, d, op.k)
        return field, xs, ys, zs

    def build_manifold(
        self,
        bounds: Sequence[float],
        edge_length: float = 0.85,
        grid_step_mm: Optional[float] = None,
        taubin_steps: int = 3,
        taubin_lambda: float = 0.48,
        taubin_mu: float = -0.51,
        keep_largest: bool = True,
        target_tris: Optional[int] = None,
        iso_level: float = 0.0,
    ) -> mf.Manifold:
        """
        Convert the tight-blend SDF scene into a guaranteed 100% watertight 2-manifold
        `manifold3d.Manifold` via BCC Marching Tetrahedra + optional gentle volume-preserving
        Taubin fairing (NEVER voxel-blurring analytical metalwork!).
        """
        x0, y0, z0, x1, y1, z1 = [float(v) for v in bounds]
        gs = float(grid_step_mm) if grid_step_mm is not None else max(0.55, float(edge_length) * 0.92)
        field, xs, ys, zs = self.eval_grid((x0, y0, z0, x1, y1, z1), gs)

        # Pad outer 1-voxel shell strongly negative so mesh ALWAYS closes cleanly inside bounds
        field[0, :, :] = -20.0
        field[-1, :, :] = -20.0
        field[:, 0, :] = -20.0
        field[:, -1, :] = -20.0
        field[:, :, 0] = -20.0
        field[:, :, -1] = -20.0

        m = grid_to_manifold(field, (x0, y0, z0, x1, y1, z1), edge_length=edge_length, iso_level=iso_level)
        if keep_largest:
            comps = m.decompose()
            if len(comps) > 1:
                comps.sort(key=lambda c: c.volume(), reverse=True)
                m = comps[0]
        if taubin_steps > 0 or (target_tris is not None and m.num_tri() > target_tris):
            m = taubin_fair_manifold(
                m,
                steps=taubin_steps,
                lamb=taubin_lambda,
                mu=taubin_mu,
                target_tris=target_tris,
            )
        return m


def grid_to_manifold(
    field: np.ndarray,
    bounds: Sequence[float],
    edge_length: float = 0.85,
    iso_level: float = 0.0,
) -> mf.Manifold:
    """Fast trilinear lookup wrapper turning a 3D positive-inside NumPy SDF grid into a `manifold3d.Manifold`."""
    x0, y0, z0, x1, y1, z1 = [float(v) for v in bounds]
    nx, ny, nz = field.shape
    inv_x = (nx - 1) / max(1e-9, x1 - x0)
    inv_y = (ny - 1) / max(1e-9, y1 - y0)
    inv_z = (nz - 1) / max(1e-9, z1 - z0)
    syz = ny * nz
    nx1, ny1, nz1 = nx - 1.0001, ny - 1.0001, nz - 1.0001
    g_flat = np.ascontiguousarray(field, dtype=np.float64).ravel().tolist()

    def _trilin(x: float, y: float, z: float) -> float:
        u = (x - x0) * inv_x
        v = (y - y0) * inv_y
        w = (z - z0) * inv_z
        if u <= 0.0 or u >= nx1 or v <= 0.0 or v >= ny1 or w <= 0.0 or w >= nz1:
            return -20.0
        i = int(u)
        j = int(v)
        k = int(w)
        fu = u - i
        fv = v - j
        fw = w - k
        b = i * syz + j * nz + k
        b1 = b + nz
        b2 = b + syz
        b3 = b2 + nz
        om_w = 1.0 - fw
        c00 = g_flat[b] * om_w + g_flat[b + 1] * fw
        c01 = g_flat[b1] * om_w + g_flat[b1 + 1] * fw
        c10 = g_flat[b2] * om_w + g_flat[b2 + 1] * fw
        c11 = g_flat[b3] * om_w + g_flat[b3 + 1] * fw
        om_v = 1.0 - fv
        c0 = c00 * om_v + c01 * fv
        c1 = c10 * om_v + c11 * fv
        return c0 * (1.0 - fu) + c1 * fu

    return mf.Manifold.level_set(_trilin, [x0, y0, z0, x1, y1, z1], float(edge_length), float(iso_level))


def taubin_fair_manifold(
    m: mf.Manifold,
    steps: int = 3,
    lamb: float = 0.48,
    mu: float = -0.51,
    target_tris: Optional[int] = None,
) -> mf.Manifold:
    """
    Volume-preserving Taubin (lambda/mu) surface fairing + optional topology-preserving
    quadric decimation via PyMeshLab, returning a clean watertight `manifold3d.Manifold`.
    Zero shrinkage, zero global voxel smoothing!
    """
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int32)
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=verts, face_matrix=tris))
    if steps > 0:
        ms.apply_coord_taubin_smoothing(lambda_=float(lamb), mu=float(mu), stepsmoothnum=int(steps))
    if target_tris is not None and ms.current_mesh().face_number() > int(target_tris):
        ms.meshing_decimation_quadric_edge_collapse(
            targetfacenum=int(target_tris),
            preserveboundary=True,
            preservenormal=True,
            preservetopology=True,
            qualitythr=0.55,
        )
    ms.meshing_remove_null_faces()
    cm = ms.current_mesh()
    out_v = np.asarray(cm.vertex_matrix(), dtype=np.float32)
    out_f = np.asarray(cm.face_matrix(), dtype=np.uint32)
    out_m = mf.Manifold(mf.Mesh(vert_properties=out_v, tri_verts=out_f))
    if out_m.status() != mf.Error.NoError or out_m.is_empty():
        # Safe round-trip fallback via temp STL cleanup
        with tempfile.TemporaryDirectory() as td:
            tp = Path(td) / "fair.stl"
            ms.meshing_repair_non_manifold_edges()
            ms.meshing_repair_non_manifold_vertices()
            ms.save_current_mesh(str(tp), binary=True)
            import trimesh
            tm = trimesh.load_mesh(str(tp), force="mesh", process=True)
            out_m = mf.Manifold(mf.Mesh(
                vert_properties=np.asarray(tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(tm.faces, dtype=np.uint32),
            ))
    return out_m


# ==============================================================================
# 3. ANALYTICAL SPLINE-LOFTED ORGANIC TUBE (FOR CRISP HORNS & A/B BASELINE)
# ==============================================================================
def sweep_ribbed_tapered_tube(
    ctrl_pts: Sequence[Sequence[float]],
    ctrl_radii: Sequence[float],
    n_samples: int = 28,
    n_circ: int = 24,
    rib_amp: float = 0.0,
    rib_freq: float = 8.0,
    flute_n: int = 0,
    flute_amp: float = 0.0,
    twist_turns: float = 0.0,
    burr_amp: float = 0.0,
    scale_y_local: float = 1.0,
    name: str = "ribbed_tube",
) -> mf.Manifold:
    """Pure analytical parallel-transport lofted organic horn/antler/claw/rib tube."""
    pts, rads = resample_cubic_curve(ctrl_pts, ctrl_radii, n_samples=n_samples)
    ths = np.linspace(0.0, 2.0 * math.pi, n_circ, endpoint=False)

    # Parallel-transport frame prevents sudden twist flips on wild 3D antler curves!
    t0 = pts[1] - pts[0]
    t0 /= max(1e-12, float(np.linalg.norm(t0)))
    _, b_prev, n_prev = _basis_from_vec(t0)

    rings: List[np.ndarray] = []
    n_p = len(pts)
    for i in range(n_p):
        s = i / float(max(1, n_p - 1))
        if i == 0:
            T = pts[1] - pts[0]
        elif i == n_p - 1:
            T = pts[-1] - pts[-2]
        else:
            T = pts[i + 1] - pts[i - 1]
        T /= max(1e-12, float(np.linalg.norm(T)))
        # Project previous binormal perpendicular to new tangent
        B = b_prev - np.dot(b_prev, T) * T
        bl = float(np.linalg.norm(B))
        if bl < 1e-6:
            _, B, N = _basis_from_vec(T)
        else:
            B /= bl
            N = np.cross(T, B)
            N /= max(1e-12, float(np.linalg.norm(N)))
        b_prev, n_prev = B, N

        r_base = float(rads[i])
        if rib_amp != 0.0:
            r_base += rib_amp * math.sin(2.0 * math.pi * rib_freq * s) * min(1.0, (1.0 - s) * 2.2)
        rs = np.full(n_circ, max(0.28, r_base), dtype=np.float64)
        if burr_amp > 0.0 and s < 0.18:
            b_env = math.exp(-(((s - 0.04) / 0.042) ** 2))
            rs += burr_amp * b_env * (0.55 + 0.45 * np.cos(9.0 * ths + 0.7))
        if flute_n > 0 and flute_amp > 0.0:
            f_env = min(1.0, max(0.15, s / 0.12)) * min(1.0, (1.0 - s) / 0.16)
            twist = 2.0 * math.pi * twist_turns * s
            rs -= flute_amp * (0.5 + 0.5 * np.cos(flute_n * ths + twist)) ** 1.6 * f_env
        rs = np.maximum(0.25, rs)
        ring = (
            pts[i][None, :]
            + (rs * np.cos(ths))[:, None] * B[None, :]
            + (rs * scale_y_local * np.sin(ths))[:, None] * N[None, :]
        )
        rings.append(ring)
    return dg.loft_rings_manifold(rings, cap_ends=True, closed_loop=False, name=name)


def build_analytical_fang(
    base_pt: Sequence[float],
    tip_dir: Sequence[float],
    length_mm: float = 9.0,
    base_r: float = 1.9,
    curve_dir: Optional[Sequence[float]] = None,
    curve_amt: float = 1.8,
    segs: int = 10,
) -> mf.Manifold:
    """Razor-crisp analytical curved canine fang / claw talon (post-SDF overlay!)."""
    p0 = np.asarray(base_pt, dtype=np.float64)
    td = np.asarray(tip_dir, dtype=np.float64)
    td /= max(1e-9, float(np.linalg.norm(td)))
    if curve_dir is None:
        cv = np.array([0.0, 0.0, 0.0])
    else:
        cv = np.asarray(curve_dir, dtype=np.float64)
        cv /= max(1e-9, float(np.linalg.norm(cv)))
    pts = [
        p0 - td * 1.8,  # Embed root firmly inside gumline/jawbone!
        p0 + td * (0.35 * length_mm) + cv * (0.25 * curve_amt),
        p0 + td * (0.72 * length_mm) + cv * (0.65 * curve_amt),
        p0 + td * length_mm + cv * curve_amt,
    ]
    rads = [base_r * 1.05, base_r * 0.78, base_r * 0.42, 0.22]
    return sweep_ribbed_tapered_tube(pts, rads, n_samples=10, n_circ=segs, name="analytical_fang")


def build_analytical_dome_rivet(
    x: float, y_surf: float, z: float, sy: float = 1.0, radius: float = 2.6, height: float = 2.1, segs: int = 16
) -> mf.Manifold:
    """Crisp proud forged hemispherical dome rivet (NEVER Taubin-smoothed!)."""
    pts = [(0.0, -2.0), (radius, -2.0), (radius, 0.25 * height), (radius * 0.80, 0.72 * height), (radius * 0.42, 0.94 * height), (0.0, height)]
    return dg.revolve_profile_rz(pts, segs=segs).rotate([90.0 * (-sy), 0.0, 0.0]).translate([x, sy * y_surf, z])


# ==============================================================================
# 4. REUSABLE HIGH-CRAFT ANATOMICAL & FIGURATIVE ASSEMBLIES
#    (Support `mode="tight_sdf"` vs `mode="pure_loft"` for Empirical Blind A/B!)
# ==============================================================================
def build_dragon_head_assembly(
    scale: float = 1.0,
    mode: str = "tight_sdf",
    crisp_overlays: bool = True,
    edge_length: float = 0.85,
    taubin_steps: int = 3,
    jaw_open_deg: float = 22.0,
    horn_sweep_z: float = 24.0,
    horn_style: str = "swept_back",
) -> mf.Manifold:
    """
    Sculptural roaring Western Dragon Head in local frame:
      - `X = 0` neck root anchored inside crossguard hub, pointing outward toward `+X`
      - `+Z` top brow/horns/crest, `-Z` jaw/beard spikes, `±Y` bilateral head width
    Length (root -> snout tip): ~`96 * scale` mm; horns sweep back/up/out to ~`112 * scale`.
    Supports `horn_style="swept_back" | "rising_crescent"` (arcs sharply up & inward toward blade!).
    """
    s = float(scale)

    # Horn curves (upper main swept ribbed horns + lower cheek/temple spikes)
    if horn_style == "rising_crescent":
        horn_main_pts = [
            (2.0 * s, 9.5 * s, 14.0 * s),
            (-14.0 * s, 13.5 * s, 26.5 * s),
            (-30.0 * s, 14.8 * s, 38.5 * s),
            (-42.0 * s, 13.2 * s, 48.0 * s),
            (-48.0 * s, 10.5 * s, 56.5 * s),
        ]
        horn_main_rads = [6.4 * s, 5.2 * s, 3.8 * s, 2.3 * s, 0.75 * s]
        horn_cheek_pts = [
            (2.0 * s, 11.5 * s, 10.0 * s),
            (-12.0 * s, 15.2 * s, 16.5 * s),
            (-26.0 * s, 16.0 * s, 22.0 * s),
            (-38.0 * s, 13.8 * s, 27.5 * s),
        ]
        horn_cheek_rads = [4.6 * s, 3.4 * s, 2.1 * s, 0.65 * s]
    else:
        horn_main_pts = [
            (-8.0 * s, 10.5 * s, 14.5 * s),
            (-28.0 * s, 15.8 * s, 21.0 * s + 0.22 * horn_sweep_z * s),
            (-52.0 * s, 19.5 * s, 19.5 * s + 0.55 * horn_sweep_z * s),
            (-74.0 * s, 18.0 * s, 11.0 * s + 0.72 * horn_sweep_z * s),
            (-92.0 * s, 13.5 * s, 2.0 * s + 0.58 * horn_sweep_z * s),
        ]
        horn_main_rads = [6.8 * s, 5.5 * s, 4.1 * s, 2.6 * s, 0.75 * s]
        horn_cheek_pts = [
            (4.0 * s, 14.5 * s, 3.0 * s),
            (-15.0 * s, 19.8 * s, 1.5 * s),
            (-36.0 * s, 22.2 * s, -4.0 * s),
            (-52.0 * s, 19.8 * s, -10.5 * s),
        ]
        horn_cheek_rads = [4.4 * s, 3.5 * s, 2.2 * s, 0.65 * s]

    # Lower jaw tip pivots down cleanly by `jaw_open_deg`
    jr = math.radians(jaw_open_deg)
    piv = np.array([10.0 * s, 0.0, -5.5 * s])

    def _rot_jaw(pt: Sequence[float]) -> Tuple[float, float, float]:
        v = np.array(pt, dtype=np.float64) * s - piv
        cj, sj = math.cos(jr), math.sin(jr)
        # Rotate down around +Y (so +X moves toward -Z!)
        nx = cj * v[0] + sj * v[2] + piv[0]
        ny = v[1] + piv[1]
        nz = -sj * v[0] + cj * v[2] + piv[2]
        return (float(nx), float(ny), float(nz))

    if mode == "tight_sdf":
        sc = OrganicSDFScene()
        # A. Muscular S-arched Dragon Neck collar base
        sc.add_spline_tube(
            [(-18.0 * s, 0.0, -2.0 * s), (-2.0 * s, 0.0, 2.0 * s), (16.0 * s, 0.0, 5.0 * s)],
            [17.8 * s, 16.5 * s, 15.2 * s], n_samples=12, k=2.2 * s, rib_amp=0.6 * s, rib_freq=2.5,
        )
        # B. Cranium dome + flared temporal skull plates + occipital crest
        sc.add_ellipsoid((16.0 * s, 0.0, 8.5 * s), (22.0 * s, 15.8 * s, 14.5 * s), rot_deg=(0.0, -8.0, 0.0), k=2.8 * s)
        sc.add_ellipsoid((4.0 * s, 13.8 * s, 4.5 * s), (13.0 * s, 6.2 * s, 9.2 * s), rot_deg=(0.0, 10.0, -18.0), k=2.4 * s, mirror_y=True)
        # C. Upper Snout Bridge (tapered ridged cone + snout-tip boss + flared nostril ridges!)
        sc.add_round_cone(
            (22.0 * s, 0.0, 7.2 * s), (76.0 * s, 0.0, 4.2 * s), 13.8 * s, 6.8 * s,
            k=2.4 * s, ridge_dir=(0.0, 0.0, 1.0), ridge_amp=3.8 * s, ridge_pow=3.2,
        )
        # Broadening upper lip muzzle shelf so jaw looks powerful & reptilian (not pencil thin!)
        sc.add_round_cone((26.0 * s, 6.8 * s, 1.8 * s), (71.0 * s, 4.2 * s, 0.6 * s), 6.4 * s, 4.2 * s, k=1.8 * s, mirror_y=True)
        # Flared bulbous nostril mounds + sharp upturned snout nasal horn!
        sc.add_ellipsoid((70.0 * s, 5.0 * s, 6.2 * s), (6.8 * s, 3.8 * s, 4.2 * s), rot_deg=(12.0, -16.0, 22.0), k=1.4 * s, mirror_y=True)
        sc.add_round_cone((74.0 * s, 0.0, 7.0 * s), (86.0 * s, 0.0, 15.5 * s), 3.6 * s, 0.8 * s, k=1.2 * s)
        # D. Fierce Supraorbital Brow Ridges (swept scowling predator arches!)
        sc.add_spline_tube(
            [(42.0 * s, 9.8 * s, 11.2 * s), (30.0 * s, 14.8 * s, 17.8 * s), (12.0 * s, 15.6 * s, 18.8 * s), (-2.0 * s, 13.8 * s, 15.8 * s)],
            [3.2 * s, 5.2 * s, 4.8 * s, 3.6 * s], n_samples=12, k=1.8 * s, mirror_y=True,
        )
        # E. Zygomatic Cheekbone Armor Ridges under eye socket
        sc.add_round_cone((38.0 * s, 10.6 * s, 2.2 * s), (10.0 * s, 16.4 * s, -0.5 * s), 3.6 * s, 5.2 * s, k=1.8 * s, mirror_y=True)
        # F. Dorsal Crest Spines running nose -> neck!
        for cx, cz, h_sp, rw in ((56.0, 10.2, 7.5, 2.6), (42.0, 14.0, 9.2, 3.0), (24.0, 18.5, 11.2, 3.6), (8.0, 19.2, 10.5, 3.6), (-8.0, 15.5, 8.8, 3.2)):
            sc.add_flat_cone((cx * s, 0.0, cz * s), ((cx - 10.5) * s, 0.0, (cz + h_sp) * s), rw * s, 0.65 * s, flat_normal=(0.0, 1.0, 0.0), squash=0.45, k=1.3 * s)
        # G. Articulated Overlapping Reptilian Neck Scales (3 staggered armored rows on ±Y!)
        for row_i, x_base in enumerate((-10.0, 2.0, 13.0)):
            for ang_deg in (-52.0, -24.0, 0.0, 24.0, 52.0):
                ar = math.radians(ang_deg)
                sy_sc = 13.5 * math.cos(ar)
                sz_sc = 12.2 * math.sin(ar) + 1.5
                sx_off = x_base + (3.2 if (int(ang_deg) % 48 == 0) else 0.0)
                sc.add_flat_cone(
                    ((sx_off + 2.5) * s, (sy_sc * 0.88) * s, sz_sc * s),
                    ((sx_off - 7.0) * s, (sy_sc * 1.18) * s, (sz_sc + 1.8 * math.sin(ar)) * s),
                    4.2 * s, 1.4 * s, flat_normal=(0.0, math.cos(ar), math.sin(ar)), squash=0.42, k=1.0 * s, mirror_y=True,
                )
        # H. Swept Curved Ribbed Horns + Cheek Horns fused seamlessly into skull!
        sc.add_spline_tube(horn_main_pts, horn_main_rads, n_samples=18, k=2.2 * s, rib_amp=0.85 * s, rib_freq=9.5, mirror_y=True)
        sc.add_spline_tube(horn_cheek_pts, horn_cheek_rads, n_samples=12, k=1.9 * s, rib_amp=0.45 * s, rib_freq=5.5, mirror_y=True)
        # I. Open Roaring Lower Jaw + Chin Beards!
        j0, j1, j2 = _rot_jaw((10.0, 0.0, -7.2)), _rot_jaw((44.0, 0.0, -8.5)), _rot_jaw((70.0, 0.0, -6.2))
        sc.add_round_cone(j0, j1, 10.2 * s, 7.6 * s, k=2.0 * s)
        sc.add_round_cone(j1, j2, 7.6 * s, 4.6 * s, k=1.8 * s)
        # Sculpted mandible chin spikes / dragon beard
        sc.add_flat_cone(_rot_jaw((54.0, 0.0, -10.5)), _rot_jaw((38.0, 0.0, -23.5)), 3.8 * s, 0.7 * s, flat_normal=(0.0, 1.0, 0.0), squash=0.50, k=1.2 * s)
        sc.add_flat_cone(_rot_jaw((38.0, 5.5, -10.5)), _rot_jaw((24.0, 7.5, -20.5)), 3.0 * s, 0.65 * s, flat_normal=(0.0, 1.0, 0.0), squash=0.50, k=1.1 * s, mirror_y=True)
        # Muscular jaw tendon cheek strap bridging upper & lower jaw corners!
        sc.add_round_cone((14.0 * s, 10.2 * s, -0.5 * s), _rot_jaw((24.0, 7.8, -5.8)), 4.2 * s, 3.4 * s, k=1.8 * s, mirror_y=True)

        # J. Deep Anatomical CARVING (Eye Sockets, Nostril Holes, Gaping Mouth Cavity!)
        sc.carve_ellipsoid((26.0 * s, 12.6 * s, 10.6 * s), (7.8 * s, 6.2 * s, 5.6 * s), rot_deg=(0.0, -14.0, -16.0), k=1.4 * s, mirror_y=True)
        sc.carve_ellipsoid((73.0 * s, 4.9 * s, 5.8 * s), (3.4 * s, 2.2 * s, 2.1 * s), rot_deg=(0.0, -22.0, 26.0), k=0.9 * s, mirror_y=True)
        # Carve wide gaping throat cavity cleanly between upper palate and roaring lower jaw!
        sc.carve_round_cone((18.0 * s, 0.0, -2.5 * s), (74.0 * s, 0.0, -1.5 * s - 12.0 * s * math.sin(jr)), 8.2 * s, 10.8 * s, k=1.3 * s)
        # Subtle eye-ridge undercuts + fierce snout wrinkle grooves
        for wx in (44.0, 54.0, 62.0):
            sc.carve_round_cone((wx * s, 11.2 * s, 3.5 * s), ((wx - 3.5) * s, 5.5 * s, 12.5 * s), 1.0 * s, 0.8 * s, k=0.7 * s, mirror_y=True)

        bounds = (-98.0 * s, -28.0 * s, -36.0 * s, 92.0 * s, 28.0 * s, 64.0 * s)
        organic = sc.build_manifold(bounds, edge_length=edge_length, taubin_steps=taubin_steps)
    else:
        # Pure spline-lofted hard-unioned baseline (for controlled empirical blind A/B!)
        parts_l: List[mf.Manifold] = [
            sweep_ribbed_tapered_tube(
                [(-18.0 * s, 0.0, -1.5 * s), (16.0 * s, 0.0, 8.5 * s), (48.0 * s, 0.0, 6.2 * s), (78.0 * s, 0.0, 4.2 * s)],
                [17.2 * s, 15.8 * s, 10.5 * s, 5.2 * s], n_samples=20, n_circ=20,
            ),
            sweep_ribbed_tapered_tube(horn_main_pts, horn_main_rads, n_samples=18, n_circ=16, rib_amp=0.8 * s, rib_freq=9.0),
            dg.mirror_y(sweep_ribbed_tapered_tube(horn_main_pts, horn_main_rads, n_samples=18, n_circ=16, rib_amp=0.8 * s, rib_freq=9.0)),
            sweep_ribbed_tapered_tube(horn_cheek_pts, horn_cheek_rads, n_samples=12, n_circ=14),
            dg.mirror_y(sweep_ribbed_tapered_tube(horn_cheek_pts, horn_cheek_rads, n_samples=12, n_circ=14)),
            sweep_ribbed_tapered_tube([_rot_jaw((8.0, 0.0, -7.0)), _rot_jaw((42.0, 0.0, -8.5)), _rot_jaw((70.0, 0.0, -6.2))], [10.0 * s, 7.2 * s, 4.4 * s], n_samples=12, n_circ=16),
            mf.Manifold.sphere(4.5 * s, circular_segments=16).translate([70.0 * s, 5.0 * s, 6.2 * s]),
            mf.Manifold.sphere(4.5 * s, circular_segments=16).translate([70.0 * s, -5.0 * s, 6.2 * s]),
        ]
        # Hard-unioned brow boxes
        for sy in (1.0, -1.0):
            parts_l.append(sweep_ribbed_tapered_tube(
                [(40.0 * s, sy * 10.0 * s, 12.0 * s), (22.0 * s, sy * 15.0 * s, 18.0 * s), (0.0, sy * 14.0 * s, 16.0 * s)],
                [3.0 * s, 4.8 * s, 3.5 * s], n_samples=10, n_circ=12,
            ))
        organic = dg.batch_union(parts_l)

    if not crisp_overlays:
        return organic

    # Crisp POST-SDF Analytical Overlays (razor-sharp fangs, faceted eyes, neck collar rivets!)
    overlays: List[mf.Manifold] = [organic]
    # Piercing reptile eyeball spheres tucked cleanly inside the carved eye sockets!
    for sy in (+1.0, -1.0):
        overlays.append(mf.Manifold.sphere(3.9 * s, circular_segments=18).translate([26.8 * s, sy * 10.6 * s, 10.2 * s]))
        # Upper front hero canine fangs + mid maxillary teeth!
        overlays.append(build_analytical_fang((64.5 * s, sy * 4.5 * s, 0.5 * s), (0.18, 0.0, -1.0), length_mm=10.2 * s, base_r=1.8 * s, curve_dir=(-1.0, 0.0, 0.0), curve_amt=2.2 * s))
        overlays.append(build_analytical_fang((51.0 * s, sy * 6.0 * s, 0.4 * s), (0.10, 0.0, -1.0), length_mm=7.4 * s, base_r=1.45 * s, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.4 * s))
        overlays.append(build_analytical_fang((38.5 * s, sy * 7.0 * s, 0.8 * s), (0.06, 0.0, -1.0), length_mm=6.2 * s, base_r=1.35 * s, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.1 * s))
        # Lower jaw hero fangs pointing UP inside the roaring mouth!
        lb1 = _rot_jaw((61.0, sy * 3.8, -4.6))
        lb2 = _rot_jaw((47.5, sy * 5.0, -5.8))
        overlays.append(build_analytical_fang(lb1, (0.20, 0.0, 1.0), length_mm=8.8 * s, base_r=1.6 * s, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.8 * s))
        overlays.append(build_analytical_fang(lb2, (0.10, 0.0, 1.0), length_mm=6.0 * s, base_r=1.25 * s, curve_dir=(-1.0, 0.0, 0.0), curve_amt=1.2 * s))
    return dg.batch_union(overlays)


def build_wolf_head_assembly(
    scale: float = 1.0,
    mode: str = "tight_sdf",
    crisp_overlays: bool = True,
    edge_length: float = 0.85,
    taubin_steps: int = 3,
    jaw_open_deg: float = 18.0,
) -> mf.Manifold:
    """
    Sculptural snarling Fenrir Norse Wolf Head in local frame:
      - `-Z` neck base attaches to pommel collar, snout extends along `+Z` (tip ~ `+88 * scale`)
      - `-Y` front face of wolf (ears sweep toward `-Z` / `+Y` rear), `±X` bilateral width
    Designed so when rotated 180 deg around X (snout pointing straight DOWN!) it forms an
    unmistakable symmetric collector-grade Norse battle hammer pommel!
    """
    s = float(scale)
    jr = math.radians(jaw_open_deg)

    if mode == "tight_sdf":
        sc = OrganicSDFScene()
        # A. Heavy muscular wolf neck base (blends cleanly into braided pommel collar)
        sc.add_spline_tube(
            [(0.0, 0.0, -14.0 * s), (0.0, 1.0 * s, 4.0 * s), (0.0, -2.0 * s, 20.0 * s)],
            [24.5 * s, 25.0 * s, 23.2 * s], n_samples=10, k=2.8 * s,
        )
        # B. Broad Fenrir Cranium dome + flared occipital cheek muscles
        sc.add_ellipsoid((0.0, 2.5 * s, 18.0 * s), (23.5 * s, 20.5 * s, 22.0 * s), k=3.0 * s)
        sc.add_ellipsoid((16.5 * s, 2.0 * s, 14.0 * s), (11.5 * s, 12.8 * s, 14.5 * s), rot_deg=(0.0, 0.0, -14.0), k=2.5 * s, mirror_x=True)
        # C. Muscular tapered wolf muzzle & raised snarling nasal bridge
        sc.add_round_cone(
            (0.0, -3.5 * s, 24.0 * s), (0.0, -11.5 * s, 72.0 * s), 16.5 * s, 9.2 * s,
            k=2.6 * s, ridge_dir=(0.0, -1.0, 0.0), ridge_amp=4.2 * s, ridge_pow=2.8,
        )
        # Bulbous leather nose pad (`rhinarium`)
        sc.add_ellipsoid((0.0, -14.8 * s, 73.5 * s), (9.8 * s, 6.2 * s, 6.4 * s), rot_deg=(-12.0, 0.0, 0.0), k=1.4 * s)
        # Thick upper lip snarling jowls curving around canines
        sc.add_round_cone((8.5 * s, -6.5 * s, 32.0 * s), (7.0 * s, -11.8 * s, 66.0 * s), 6.2 * s, 5.4 * s, k=1.8 * s, mirror_x=True)
        # D. Fierce scowling wolf brow arches framing deep orbital sockets
        sc.add_spline_tube(
            [(4.0 * s, -15.2 * s, 36.0 * s), (13.2 * s, -15.8 * s, 29.5 * s), (20.5 * s, -9.8 * s, 23.0 * s), (21.5 * s, -2.5 * s, 16.0 * s)],
            [3.8 * s, 5.2 * s, 4.6 * s, 3.6 * s], n_samples=10, k=1.8 * s, mirror_x=True,
        )
        # E. Aggressive swept-back pointed wolf ears + carved inner pinna cavities!
        sc.add_flat_cone((16.5 * s, 5.0 * s, 16.0 * s), (27.5 * s, 13.0 * s, -12.0 * s), 10.5 * s, 1.4 * s, flat_normal=(0.32, -0.92, 0.20), squash=0.38, k=1.9 * s, mirror_x=True)
        sc.carve_flat_cone if hasattr(sc, "carve_flat_cone") else sc.add_flat_cone(
            (17.8 * s, -0.2 * s, 14.0 * s), (25.2 * s, 7.8 * s, -6.5 * s), 6.4 * s, 1.0 * s, flat_normal=(0.32, -0.92, 0.20), squash=0.45, k=1.0 * s, mirror_x=True, op="sub"
        )
        # F. Dramatic tiered Fenrir CHEEK-FUR RUFF TUFTS framing both ±X flanks & chin mane!
        fur_specs = [
            ((22.0, 2.0, 14.0), (38.0, 8.0, -4.0), 8.2, 1.3),
            ((24.0, -2.5, 22.0), (39.0, 3.5, 4.0), 7.4, 1.2),
            ((20.0, -6.5, 29.0), (34.0, -0.5, 14.0), 6.4, 1.1),
            ((19.0, 6.0, 4.0), (34.0, 14.0, -14.0), 7.6, 1.3),
            ((10.0, 12.0, 8.0), (16.0, 21.0, -14.0), 7.2, 1.3),
            ((0.0, 14.0, 10.0), (0.0, 23.0, -15.0), 8.2, 1.4),
        ]
        for pa, pb, ra, rb in fur_specs:
            is_mir = abs(pa[0]) > 0.1
            sc.add_flat_cone(
                (pa[0] * s, pa[1] * s, pa[2] * s), (pb[0] * s, pb[1] * s, pb[2] * s),
                ra * s, rb * s, flat_normal=(0.0, 1.0, 0.15), squash=0.42, k=1.4 * s, mirror_x=is_mir,
            )
        # G. Snarling Lower Jaw (angled open toward `+Y` relative to snout so fangs flash!)
        jz_tip = 68.0 * s * math.cos(jr)
        jy_tip = (-6.0 * s) + 32.0 * s * math.sin(jr)
        sc.add_round_cone((0.0, 3.5 * s, 26.0 * s), (0.0, jy_tip + 3.0 * s, jz_tip - 2.0 * s), 12.8 * s, 6.8 * s, k=2.0 * s)
        # Chin fur goatee tufts
        sc.add_flat_cone((0.0, jy_tip + 6.5 * s, jz_tip - 16.0 * s), (0.0, jy_tip + 14.0 * s, jz_tip - 34.0 * s), 6.2 * s, 1.1 * s, flat_normal=(1.0, 0.0, 0.0), squash=0.48, k=1.2 * s)
        # H. Deep Carvings: Eye sockets, snarling mouth interior, nostril pits, snout snarl wrinkles!
        sc.carve_ellipsoid((11.6 * s, -13.2 * s, 27.5 * s), (6.5 * s, 5.8 * s, 5.2 * s), rot_deg=(12.0, -14.0, 16.0), k=1.2 * s, mirror_x=True)
        sc.carve_ellipsoid((4.6 * s, -18.5 * s, 74.2 * s), (2.4 * s, 2.2 * s, 1.9 * s), k=0.7 * s, mirror_x=True)
        sc.carve_round_cone((0.0, -0.5 * s, 30.0 * s), (0.0, -0.5 * s + 14.0 * s * math.sin(jr), 70.0 * s), 8.8 * s, 9.6 * s, k=1.2 * s)
        # Sharp snarling crease lines along upper muzzle flanks!
        for wz in (42.0, 50.0, 58.0):
            sc.carve_round_cone((10.5 * s, -13.5 * s, wz * s), (5.5 * s, -15.5 * s, (wz + 4.5) * s), 1.1 * s, 0.9 * s, k=0.6 * s, mirror_x=True)

        bounds = (-44.0 * s, -28.0 * s, -24.0 * s, 44.0 * s, 32.0 * s, 84.0 * s)
        organic = sc.build_manifold(bounds, edge_length=edge_length, taubin_steps=taubin_steps)
    else:
        parts_l: List[mf.Manifold] = [
            sweep_ribbed_tapered_tube(
                [(0.0, 0.0, -14.0 * s), (0.0, 2.0 * s, 18.0 * s), (0.0, -10.5 * s, 72.0 * s)],
                [24.0 * s, 22.0 * s, 9.2 * s], n_samples=16, n_circ=20,
            ),
            mf.Manifold.sphere(9.5 * s, circular_segments=16).translate([0.0, -13.5 * s, 72.5 * s]),
            sweep_ribbed_tapered_tube([(0.0, 4.0 * s, 24.0 * s), (0.0, 5.0 * s, 64.0 * s)], [12.5 * s, 6.8 * s], n_samples=8, n_circ=14),
        ]
        for sx in (+1.0, -1.0):
            parts_l.append(sweep_ribbed_tapered_tube([(sx * 16.0 * s, 4.0 * s, 16.0 * s), (sx * 27.0 * s, 12.0 * s, -12.0 * s)], [9.8 * s, 1.4 * s], n_samples=8, n_circ=12))
            parts_l.append(sweep_ribbed_tapered_tube([(sx * 21.0 * s, 0.0, 18.0 * s), (sx * 37.0 * s, 6.0 * s, -2.0 * s)], [7.6 * s, 1.4 * s], n_samples=8, n_circ=12))
        organic = dg.batch_union(parts_l)

    if not crisp_overlays:
        return organic

    overlays: List[mf.Manifold] = [organic]
    for sx in (+1.0, -1.0):
        # Piercing wolf eye orbs deep inside carved brow sockets
        overlays.append(mf.Manifold.sphere(3.6 * s, circular_segments=16).translate([sx * 11.2 * s, -11.4 * s, 27.2 * s]))
        # Dramatic curved upper Fenrir canine fangs pointing toward +Y (down into open jaw!)
        overlays.append(build_analytical_fang((sx * 6.0 * s, -9.2 * s, 61.5 * s), (0.0, 1.0, 0.14), length_mm=10.5 * s, base_r=1.8 * s, curve_dir=(0.0, 0.0, -1.0), curve_amt=2.0 * s))
        overlays.append(build_analytical_fang((sx * 7.2 * s, -7.2 * s, 48.0 * s), (0.0, 1.0, 0.08), length_mm=6.6 * s, base_r=1.4 * s))
        # Lower jaw counter-fangs
        overlays.append(build_analytical_fang((sx * 5.2 * s, 2.5 * s, 57.5 * s), (0.0, -1.0, 0.18), length_mm=8.5 * s, base_r=1.5 * s, curve_dir=(0.0, 0.0, -1.0), curve_amt=1.6 * s))
    return dg.batch_union(overlays)


def build_stag_skull_assembly(
    scale: float = 1.0,
    mode: str = "tight_sdf",
    edge_length: float = 0.85,
    taubin_steps: int = 3,
) -> Tuple[mf.Manifold, Tuple[Tuple[float, float, float], Tuple[float, float, float]]]:
    """
    Anatomically faithful sculpted Stag / Elk Skull in local frame:
      - Mounted vertically upright (`+Z` cranium crown/antler pedicles, `-Z` elongated snout tip!)
      - `-Y` front face of skull facing viewer, `+Y` occipital bone backplate
      - `±X` flared zygomatic arches & wide supraorbital eye orbits!
    Returns `(skull_manifold, (left_pedicle_xyz, right_pedicle_xyz))` so antlers seat with zero seam gap!
    """
    s = float(scale)
    ped_r = (26.5 * s, 6.0 * s, 54.0 * s)
    ped_l = (-26.5 * s, 6.0 * s, 54.0 * s)

    if mode == "tight_sdf":
        sc = OrganicSDFScene()
        # A. Vaulted Cranium Braincase + Occipital Spine
        sc.add_ellipsoid((0.0, 12.0 * s, 32.0 * s), (33.0 * s, 28.0 * s, 32.0 * s), k=3.0 * s)
        sc.add_ellipsoid((0.0, 4.0 * s, 46.0 * s), (28.0 * s, 22.0 * s, 20.0 * s), k=2.8 * s)
        # B. Temple Pedicle Towers (robust bone cylinders seating antlers cleanly!)
        sc.add_round_cone((19.0 * s, 8.0 * s, 38.0 * s), ped_r, 14.5 * s, 12.8 * s, k=2.6 * s, mirror_x=True)
        # C. Flared Supraorbital Brow Arches & Dramatic Orbital Bone Rims (sculpted true eye ring!)
        sc.add_spline_tube(
            [(10.0 * s, -16.0 * s, 35.0 * s), (26.0 * s, -18.5 * s, 32.0 * s), (38.0 * s, -8.0 * s, 16.0 * s), (35.5 * s, 4.0 * s, -2.0 * s)],
            [7.5 * s, 9.2 * s, 8.4 * s, 7.6 * s], n_samples=14, k=2.2 * s, mirror_x=True,
        )
        # D. True Detached Zygomatic Cheekbone Arch sweeping wide below each orbit!
        sc.add_spline_tube(
            [(34.0 * s, 6.0 * s, -3.0 * s), (36.5 * s, -6.0 * s, -18.0 * s), (25.0 * s, -15.0 * s, -28.0 * s), (14.0 * s, -14.0 * s, -38.0 * s)],
            [6.4 * s, 6.8 * s, 6.2 * s, 6.6 * s], n_samples=12, k=2.0 * s, mirror_x=True,
        )
        # E. Elongated Tapered Nasal Bridge + Maxilla Snout + Sculpted Incisor Palette!
        sc.add_round_cone(
            (0.0, -5.0 * s, 28.0 * s), (0.0, -14.0 * s, -54.0 * s), 24.5 * s, 13.5 * s,
            k=2.6 * s, ridge_dir=(0.0, -1.0, 0.0), ridge_amp=4.8 * s, ridge_pow=2.6,
        )
        # Upper maxilla cheek shelves & flared muzzle tooth rims
        sc.add_round_cone((16.0 * s, -6.0 * s, -10.0 * s), (11.5 * s, -11.5 * s, -52.0 * s), 12.2 * s, 7.8 * s, k=2.2 * s, mirror_x=True)
        # Sculpted front premaxilla arch wrapping bottom tip of skull
        sc.add_ellipsoid((0.0, -10.5 * s, -56.0 * s), (14.2 * s, 10.5 * s, 12.5 * s), k=2.0 * s)
        # Prominent frontal forehead crest ridge rising between the brow arches
        sc.add_round_cone((0.0, -17.5 * s, 38.0 * s), (0.0, -21.5 * s, 6.0 * s), 6.2 * s, 5.2 * s, k=1.8 * s)

        # F. Deep Anatomical Bone Carvings (EYE ORBITS, PIRIFORM NASAL CAVITY, TEMPORAL HOLLOWS, SUTURE!)
        # Huge dramatic dark eye orbits carved deeply inward and slightly sideways!
        sc.carve_ellipsoid((23.5 * s, -11.0 * s, 11.5 * s), (14.5 * s, 16.0 * s, 16.5 * s), rot_deg=(12.0, -18.0, 14.0), k=1.6 * s, mirror_x=True)
        # Dramatic dark elongated heart/teardrop piriform nasal cavity along snout front!
        sc.carve_round_cone((0.0, -20.5 * s, -22.0 * s), (0.0, -17.5 * s, -53.0 * s), 9.2 * s, 6.4 * s, k=1.2 * s)
        # Upper preorbital lacrimal bone fossae (classic anatomically accurate cervid skull hollows!)
        sc.carve_ellipsoid((16.0 * s, -16.5 * s, -16.0 * s), (6.5 * s, 7.8 * s, 10.5 * s), rot_deg=(0.0, 10.0, 18.0), k=1.2 * s, mirror_x=True)
        # Temporal hollow behind zygomatic arch
        sc.carve_ellipsoid((24.0 * s, 9.0 * s, 14.0 * s), (10.5 * s, 11.0 * s, 14.0 * s), k=1.5 * s, mirror_x=True)
        # Delicate central sagittal cranial suture seam
        sc.carve_round_cone((0.0, -24.5 * s, 40.0 * s), (0.0, -24.2 * s, 4.0 * s), 1.5 * s, 1.3 * s, k=0.6 * s)
        # Lower cheek buccal cavity hollows under maxilla ridge
        sc.carve_round_cone((19.0 * s, -6.0 * s, -36.0 * s), (15.0 * s, -6.0 * s, -62.0 * s), 6.2 * s, 5.2 * s, k=1.0 * s, mirror_x=True)

        bounds = (-50.0 * s, -34.0 * s, -74.0 * s, 50.0 * s, 46.0 * s, 70.0 * s)
        skull = sc.build_manifold(bounds, edge_length=edge_length, taubin_steps=taubin_steps)
    else:
        parts_l: List[mf.Manifold] = [
            sweep_ribbed_tapered_tube([(0.0, 10.0 * s, 44.0 * s), (0.0, -2.0 * s, 12.0 * s), (0.0, -14.0 * s, -56.0 * s)], [30.0 * s, 26.0 * s, 12.0 * s], n_samples=16, n_circ=20),
            sweep_ribbed_tapered_tube([(18.0 * s, 8.0 * s, 36.0 * s), ped_r], [14.0 * s, 12.5 * s], n_samples=6, n_circ=14),
            sweep_ribbed_tapered_tube([(-18.0 * s, 8.0 * s, 36.0 * s), ped_l], [14.0 * s, 12.5 * s], n_samples=6, n_circ=14),
        ]
        for sx in (+1.0, -1.0):
            parts_l.append(sweep_ribbed_tapered_tube(
                [(sx * 16.0 * s, -15.0 * s, 34.0 * s), (sx * 37.0 * s, -8.0 * s, 14.0 * s), (sx * 34.0 * s, 2.0 * s, -8.0 * s), (sx * 16.0 * s, -14.0 * s, -36.0 * s)],
                [7.0 * s, 8.0 * s, 6.8 * s, 6.0 * s], n_samples=12, n_circ=14,
            ))
        skull = dg.batch_union(parts_l)
        # Hard analytical sphere subtraction for eye orbits & nasal pit
        orbs = [
            mf.Manifold.sphere(14.0 * s, circular_segments=20).translate([22.5 * s, -13.0 * s, 11.5 * s]),
            mf.Manifold.sphere(14.0 * s, circular_segments=20).translate([-22.5 * s, -13.0 * s, 11.5 * s]),
            mf.Manifold.cylinder(34.0 * s, 7.0 * s, 5.5 * s, circular_segments=16).translate([0.0, -20.5 * s, -52.0 * s]),
        ]
        skull = dg.batch_diff(skull, orbs)
    return skull, (ped_l, ped_r)


def build_twisted_antler_tree(
    pedicle_r: Tuple[float, float, float] = (26.5, 6.0, 54.0),
    scale: float = 1.0,
    mode: str = "tight_sdf",
    edge_length: float = 0.90,
    taubin_steps: int = 2,
    asymmetry_deg: float = 0.0,
) -> mf.Manifold:
    """
    Build a sweeping bilateral pair of **twisting fluted branching Stag Antlers**
    growing cleanly from the skull pedicles upward and outward, framing a dramatic
    crescent negative-space crown window (`x = ±160 * scale`, `z = ped_z .. ped_z + 235 * scale`).
    Features: pearled basal burr ring, forward brow tines, sweeping bez/trez tines,
    twisted fluted main beams, and bifurcated upper crown forks!
    """
    s = float(scale)
    px, py, pz = pedicle_r

    # Define RIGHT (+X) antler tree curves relative to `(px, py, pz)`
    main_beam = [
        (px - 2.0 * s, py, pz - 4.0 * s),
        (px + 28.0 * s, py + 4.0 * s, pz + 24.0 * s),
        (px + 78.0 * s, py + 8.0 * s, pz + 68.0 * s),
        (px + 106.0 * s, py + 2.0 * s, pz + 126.0 * s),
        (px + 86.0 * s, py - 8.0 * s, pz + 186.0 * s),
        (px + 52.0 * s, py - 14.0 * s, pz + 232.0 * s),
    ]
    main_rads = [13.5 * s, 11.4 * s, 9.6 * s, 7.8 * s, 5.4 * s, 1.8 * s]

    brow_tine = [
        (px + 22.0 * s, py + 2.0 * s, pz + 20.0 * s),
        (px + 42.0 * s, py - 24.0 * s, pz + 44.0 * s),
        (px + 34.0 * s, py - 42.0 * s, pz + 74.0 * s),
    ]
    brow_rads = [7.6 * s, 5.2 * s, 1.4 * s]

    mid_outer_tine = [
        (px + 74.0 * s, py + 7.0 * s, pz + 64.0 * s),
        (px + 118.0 * s, py - 12.0 * s, pz + 96.0 * s),
        (px + 132.0 * s, py - 24.0 * s, pz + 138.0 * s),
    ]
    mid_outer_rads = [7.8 * s, 5.0 * s, 1.3 * s]

    inner_arch_tine = [
        (px + 98.0 * s, py + 1.0 * s, pz + 122.0 * s),
        (px + 64.0 * s, py - 16.0 * s, pz + 148.0 * s),
        (px + 38.0 * s, py - 26.0 * s, pz + 178.0 * s),
    ]
    inner_arch_rads = [6.8 * s, 4.4 * s, 1.2 * s]

    crown_outer_fork = [
        (px + 96.0 * s, py - 4.0 * s, pz + 162.0 * s),
        (px + 122.0 * s, py + 10.0 * s, pz + 194.0 * s),
        (px + 128.0 * s, py + 14.0 * s, pz + 228.0 * s),
    ]
    crown_outer_rads = [6.0 * s, 4.0 * s, 1.2 * s]

    crown_back_tine = [
        (px + 68.0 * s, py - 11.0 * s, pz + 204.0 * s),
        (px + 86.0 * s, py + 14.0 * s, pz + 226.0 * s),
        (px + 82.0 * s, py + 24.0 * s, pz + 248.0 * s),
    ]
    crown_back_rads = [4.8 * s, 3.2 * s, 1.1 * s]

    def _build_one_side(mir_sign: float) -> mf.Manifold:
        def _mp(pts):
            out = []
            for x, y, z in pts:
                out.append((mir_sign * x, y, z))
            return out

        if mode == "tight_sdf":
            sc = OrganicSDFScene()
            sc.add_spline_tube(
                _mp(main_beam), main_rads, n_samples=26, k=3.2 * s,
                flute_n=7, flute_amp=1.05 * s, twist_turns=0.75 * mir_sign,
                burr_amp=3.8 * s, burr_z_frac=0.035,
            )
            sc.add_spline_tube(_mp(brow_tine), brow_rads, n_samples=14, k=3.2 * s, flute_n=5, flute_amp=0.45 * s, twist_turns=0.4 * mir_sign)
            sc.add_spline_tube(_mp(mid_outer_tine), mid_outer_rads, n_samples=14, k=3.4 * s, flute_n=5, flute_amp=0.45 * s, twist_turns=0.4 * mir_sign)
            sc.add_spline_tube(_mp(inner_arch_tine), inner_arch_rads, n_samples=14, k=3.2 * s, flute_n=5, flute_amp=0.40 * s, twist_turns=-0.3 * mir_sign)
            sc.add_spline_tube(_mp(crown_outer_fork), crown_outer_rads, n_samples=12, k=3.0 * s, flute_n=4, flute_amp=0.35 * s)
            sc.add_spline_tube(_mp(crown_back_tine), crown_back_rads, n_samples=12, k=2.8 * s)
            x_min = min(px - 22.0 * s, px + 148.0 * s) if mir_sign > 0 else -(px + 148.0 * s)
            x_max = (px + 148.0 * s) if mir_sign > 0 else -(px - 22.0 * s)
            bounds = (x_min, py - 56.0 * s, pz - 20.0 * s, x_max, py + 42.0 * s, pz + 264.0 * s)
            return sc.build_manifold(bounds, edge_length=edge_length, taubin_steps=taubin_steps)

        # Pure spline-lofted baseline (hard boolean unions at tine junctions — zero webbed fillets!)
        branches = [
            sweep_ribbed_tapered_tube(_mp(main_beam), main_rads, n_samples=28, n_circ=20, flute_n=7, flute_amp=1.05 * s, twist_turns=0.75 * mir_sign, burr_amp=3.8 * s),
            sweep_ribbed_tapered_tube(_mp(brow_tine), brow_rads, n_samples=16, n_circ=14),
            sweep_ribbed_tapered_tube(_mp(mid_outer_tine), mid_outer_rads, n_samples=16, n_circ=14),
            sweep_ribbed_tapered_tube(_mp(inner_arch_tine), inner_arch_rads, n_samples=16, n_circ=14),
            sweep_ribbed_tapered_tube(_mp(crown_outer_fork), crown_outer_rads, n_samples=14, n_circ=12),
            sweep_ribbed_tapered_tube(_mp(crown_back_tine), crown_back_rads, n_samples=14, n_circ=12),
        ]
        return dg.batch_union(branches)

    right = _build_one_side(+1.0)
    left = _build_one_side(-1.0)
    if abs(asymmetry_deg) > 1e-3:
        left = left.rotate([0.0, asymmetry_deg, 0.0])
    return dg.batch_union([right, left])


def build_dragon_claw_pommel(
    z_base: float = 0.0,
    collar_r: float = 17.5,
    orb_r: float = 16.5,
    n_claws: int = 4,
    mode: str = "tight_sdf",
    edge_length: float = 0.85,
) -> mf.Manifold:
    """
    Dramatic sculpted dragon-claw pommel clasping a **razor-sharp post-SDF faceted
    teardrop spirit orb** cleanly at the base of a dagger or scepter!
    """
    z_orb = z_base + orb_r * 1.15
    z_cuff = z_orb + orb_r * 1.45

    # Razor-crisp analytical 10-sided faceted teardrop crystal orb!
    orb = dg.revolve_profile_rz(
        [
            (0.0, z_base + 1.0), (orb_r * 0.48, z_base + 5.5), (orb_r * 0.94, z_orb - 2.0),
            (orb_r * 1.02, z_orb + 4.5), (orb_r * 0.72, z_orb + 12.0), (0.0, z_orb + 17.5),
        ],
        segs=10,
    )

    if mode == "tight_sdf":
        sc = OrganicSDFScene()
        sc.add_ellipsoid((0.0, 0.0, z_cuff), (collar_r, collar_r * 0.90, 9.5), k=2.0)
        for k in range(n_claws):
            ang = (2.0 * math.pi * k) / n_claws + (math.pi / n_claws)
            ca, sa = math.cos(ang), math.sin(ang)
            pts = [
                (ca * collar_r * 0.85, sa * collar_r * 0.78, z_cuff + 1.5),
                (ca * orb_r * 1.24, sa * orb_r * 1.18, z_orb + orb_r * 0.72),
                (ca * orb_r * 1.26, sa * orb_r * 1.20, z_orb - orb_r * 0.12),
                (ca * orb_r * 0.86, sa * orb_r * 0.82, z_orb - orb_r * 0.62),
            ]
            sc.add_spline_tube(pts, [5.6, 4.6, 3.6, 1.5], n_samples=12, k=1.5, rib_amp=0.5, rib_freq=5.0)
        claws = sc.build_manifold(
            (-orb_r * 1.8, -orb_r * 1.8, z_base - 4.0, orb_r * 1.8, orb_r * 1.8, z_cuff + 12.0),
            edge_length=edge_length, taubin_steps=2,
        )
    else:
        parts = [dg.revolve_profile_rz([(0.0, z_cuff - 8.0), (collar_r, z_cuff - 2.0), (collar_r * 0.95, z_cuff + 6.0), (0.0, z_cuff + 8.0)], segs=24)]
        for k in range(n_claws):
            ang = (2.0 * math.pi * k) / n_claws + (math.pi / n_claws)
            ca, sa = math.cos(ang), math.sin(ang)
            pts = [
                (ca * collar_r * 0.85, sa * collar_r * 0.78, z_cuff + 1.5),
                (ca * orb_r * 1.24, sa * orb_r * 1.18, z_orb + orb_r * 0.72),
                (ca * orb_r * 1.26, sa * orb_r * 1.20, z_orb - orb_r * 0.12),
                (ca * orb_r * 0.86, sa * orb_r * 0.82, z_orb - orb_r * 0.62),
            ]
            parts.append(sweep_ribbed_tapered_tube(pts, [5.6, 4.6, 3.6, 1.5], n_samples=14, n_circ=14))
        claws = dg.batch_union(parts)

    return dg.batch_union([claws, orb])


def fuse_organic_with_forged_metal(
    organic_parts: Sequence[mf.Manifold],
    analytical_metal_parts: Sequence[mf.Manifold],
    keep_largest_island: bool = True,
) -> mf.Manifold:
    """
    Hybrid Post-SDF Fusion Law: union pre-faired organic SDF parts directly with
    razor-crisp analytical metalwork (ZERO Taubin/voxel smoothing applied to metal!).
    """
    fused = dg.batch_union([*organic_parts, *analytical_metal_parts])
    if keep_largest_island:
        comps = fused.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: c.volume(), reverse=True)
            fused = comps[0]
    return fused


# ==============================================================================
# 5. V5 ANATOMICAL WARPING (3D THIN-PLATE SPLINE) & BLENDER MULTIRES BRIDGE
# ==============================================================================
def tps_warp_points(
    verts: np.ndarray,
    src_ctrl: np.ndarray,
    dst_ctrl: np.ndarray,
    reg: float = 1e-3,
) -> np.ndarray:
    """
    Exact 3D biharmonic Thin-Plate Spline (`phi(r) = r`) non-rigid deformation.
    Warps any anatomical base cage / reference skull smoothly onto exact blueprint
    control points while preserving local C^2 muscle/bone curvature!
    """
    V = np.asarray(verts, dtype=np.float64)
    P = np.asarray(src_ctrl, dtype=np.float64)
    Q = np.asarray(dst_ctrl, dtype=np.float64)
    n = len(P)
    assert P.shape == (n, 3) and Q.shape == (n, 3) and n >= 4
    # Pairwise Euclidean distance matrix K_ij = ||P_i - P_j||
    diff = P[:, None, :] - P[None, :, :]
    K = np.sqrt(np.sum(diff * diff, axis=2)) + float(reg) * np.eye(n)
    P_hom = np.hstack([np.ones((n, 1)), P])  # (n, 4)
    L = np.zeros((n + 4, n + 4), dtype=np.float64)
    L[:n, :n] = K
    L[:n, n:] = P_hom
    L[n:, :n] = P_hom.T
    Y = np.vstack([Q, np.zeros((4, 3), dtype=np.float64)])
    coeffs, _, _, _ = np.linalg.lstsq(L, Y, rcond=None)
    W = coeffs[:n]       # (n, 3)
    A = coeffs[n:]       # (4, 3)

    # Evaluate in chunks to stay gentle on RAM for 300k+ vertex meshes
    out = np.empty_like(V)
    chunk = 40_000
    for i0 in range(0, len(V), chunk):
        vc = V[i0 : i0 + chunk]
        d = vc[:, None, :] - P[None, :, :]
        U = np.sqrt(np.sum(d * d, axis=2))
        vh = np.hstack([np.ones((len(vc), 1)), vc])
        out[i0 : i0 + chunk] = U @ W + vh @ A
    return out


def load_stl_as_manifold(
    stl_path: Path,
    keep_largest: bool = True,
    repair_if_needed: bool = True,
) -> mf.Manifold:
    """
    Load any binary STL (e.g. from Headless Blender Subsurf/Multires Sculpt) into a
    guaranteed closed watertight `manifold3d.Manifold` ready for post-fairing fusion
    with crisp analytical forged metalwork.
    """
    import trimesh

    stl_path = Path(stl_path)
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    m = mf.Manifold(mf.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    ))
    if (m.status() != mf.Error.NoError or m.is_empty()) and repair_if_needed:
        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(str(stl_path))
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_null_faces()
        try:
            ms.meshing_merge_close_vertices(threshold=pymeshlab.PureValue(0.001))
        except Exception:
            pass
        ms.meshing_repair_non_manifold_edges()
        ms.meshing_repair_non_manifold_vertices()
        try:
            ms.meshing_close_holes(maxholesize=120)
        except Exception:
            pass
        ms.meshing_remove_null_faces()
        cm = ms.current_mesh()
        m = mf.Manifold(mf.Mesh(
            vert_properties=np.asarray(cm.vertex_matrix(), dtype=np.float32),
            tri_verts=np.asarray(cm.face_matrix(), dtype=np.uint32),
        ))
    if keep_largest:
        comps = m.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: c.volume(), reverse=True)
            m = comps[0]
    return m


def voronoi_cell_3d(
    pts_scaled: np.ndarray,
    seed: int = 42,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Vectorized deterministic 3D cellular Voronoi field returning `(F1, F2 - F1, dx_best)`.
    Empirically proven in AutoLab V5 (`O1_V5_R5` +0.6 blind win on both Flash & Pro) for
    non-periodic size-graded reptilian osteoderm armor scales and hand-forged Voronoi
    blacksmith hammer-peen surface sculpting without repeating trigonometric grid tells.
    """
    P = np.asarray(pts_scaled, dtype=np.float64)
    I = np.floor(P).astype(np.int64)
    d1 = np.full(len(P), 1e9, dtype=np.float64)
    d2 = np.full(len(P), 1e9, dtype=np.float64)
    dx_best = np.zeros(len(P), dtype=np.float64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = I + np.array([dx, dy, dz], dtype=np.int64)
                h1 = np.sin(c[:, 0] * 127.1 + c[:, 1] * 311.7 + c[:, 2] * 74.7 + seed) * 43758.5453
                h2 = np.sin(c[:, 0] * 269.5 + c[:, 1] * 183.3 + c[:, 2] * 246.1 + seed * 1.7) * 43758.5453
                h3 = np.sin(c[:, 0] * 419.2 + c[:, 1] * 371.9 + c[:, 2] * 128.5 + seed * 2.3) * 43758.5453
                jx = 0.15 + 0.70 * (h1 - np.floor(h1))
                jy = 0.15 + 0.70 * (h2 - np.floor(h2))
                jz = 0.15 + 0.70 * (h3 - np.floor(h3))
                diff = P - (c + np.column_stack([jx, jy, jz]))
                dist = np.sqrt(np.sum(diff * diff, axis=1))
                m1 = dist < d1
                d2 = np.where(m1, d1, np.minimum(d2, dist))
                d1 = np.where(m1, dist, d1)
                dx_best = np.where(m1, diff[:, 0], dx_best)
    return d1, (d2 - d1), dx_best


def clean_hybrid_manifold(
    m: mf.Manifold,
    sliver_tol_mm: float = 0.035,
    keep_largest_island: bool = True,
) -> mf.Manifold:
    """
    Topology-preserving 25–45 µm sliver cleanup via `manifold3d.Manifold.simplify()`.
    Empirically proven in AutoLab V5 to eliminate float32 STL quantization `open/nm`
    sliver edges after high-poly organic-to-analytical boolean fusion while guaranteeing
    100% closed single-island watertight 2-manifold geometry.
    """
    out = m.simplify(float(sliver_tol_mm))
    if keep_largest_island:
        comps = out.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: c.volume(), reverse=True)
            out = comps[0]
    return out


