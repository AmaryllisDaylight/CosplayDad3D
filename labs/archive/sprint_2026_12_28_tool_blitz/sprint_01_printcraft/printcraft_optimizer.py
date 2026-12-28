#!/usr/bin/env python3
"""
sprint_01_printcraft.printcraft_optimizer
=========================================
Slicer-in-the-Loop Auto-Split, Orientation & Dual-Printer (Bambu P2S 256 mm + A1 Mini 180 mm)
`.3mf` Compiler.

Pipeline per input STL and per printer profile:
  1. Load watertight `manifold3d.Manifold` (optional continuous spine rod bore for long props).
  2. Smart seam splitter (recursive) while a piece cannot fit the build volume in ANY candidate
     orientation (incl. brim + edge clearance): candidate planes along principal + world axes,
     scored by seam perimeter, local relief roughness (normal variance along the cut band),
     balance and fit feasibility of both halves; Goldilocks +0.30 mm hidden hex keys (or hollow
     hex sleeves around the spine rod) injected per seam component, mortises verified fully
     embedded on BOTH sides.
  3. Candidate orientation generator: flattest stable convex-hull facets + principal axes +
     world axes, each with a yaw sweep (incl. 45-deg diagonal bed fit) per printer bed.
  4. Closed-loop slicer ranking: heuristic pre-rank -> top-K candidates actually sliced in Bambu
     Studio CLI (supports ON to measure real support grams); the winner is re-sliced supports OFF
     to prove ZERO floating-region warnings before choosing a support-free preset.
  5. Shelf-pack to plates and emit verified native `.3mf` kits for BOTH printers
     (`0.20mm Standard @BBL P2S` / `0.20mm Standard @BBL A1M`) + JSON telemetry report.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.parts import print_assembly as pa
from cosplaydad.cad.stl_io import export_watertight_stl

try:  # package import (pytest / benchmark) or flat import
    from . import gcode_telemetry as gt
    from . import kit_packer as kp
except ImportError:  # pragma: no cover
    import gcode_telemetry as gt  # type: ignore
    import kit_packer as kp  # type: ignore

GOLDILOCKS_TOTAL_CLEARANCE_MM = 0.30
KEY_WALL_MM = 1.8
MIN_KEY_AF_MM = 5.0
MAX_KEY_AF_MM = 16.0
SUPPORT_BRIM_MM = 8.0
PROXY_MAX_TRIS = 60_000
PROXY_TOL_MM = 0.15
FAST_PATH_PROXY = 0.01
DEFAULT_STAGING = kp.SPRINT_STAGING


# =============================================================================
# Small geometry helpers
# =============================================================================
def _heartbeat(stage: str, msg: str) -> None:
    try:
        import sys

        sup = Path(__file__).resolve().parents[1] / "sprint_supervisor"
        if str(sup.parent) not in sys.path:
            sys.path.insert(0, str(sup.parent))
        from sprint_supervisor import circuit_breaker as cb  # type: ignore

        cb.heartbeat(DEFAULT_STAGING, stage, msg)
    except Exception:
        pass


def m_to_tm(m: mf.Manifold) -> trimesh.Trimesh:
    return pa.trimesh_from_manifold(m)


def load_part(stl_path: Path) -> mf.Manifold:
    return pa.load_manifold_stl(Path(stl_path))


def rot_align(src: Sequence[float], dst: Sequence[float]) -> np.ndarray:
    """3x3 rotation mapping unit vector `src` onto `dst`."""
    return np.asarray(trimesh.geometry.align_vectors(np.asarray(src, float), np.asarray(dst, float)))[:3, :3]


def rot_z(deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def apply_rot(m: mf.Manifold, R: np.ndarray) -> mf.Manifold:
    M = np.zeros((3, 4))
    M[:3, :3] = R
    return m.transform(M.tolist())


def ground_center(m: mf.Manifold) -> mf.Manifold:
    bb = m.bounding_box()
    return m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])


def solid_islands(m: mf.Manifold) -> List[mf.Manifold]:
    """
    `Manifold.decompose()` returns internal cavities (e.g. a blind spine-rod bore) as separate
    NEGATIVE-volume shells. Re-attach every cavity to its enclosing solid via `compose` so each
    returned island is a true physical part.
    """
    comps = m.decompose()
    pos = [c for c in comps if float(c.volume()) > 0.0]
    neg = [c for c in comps if float(c.volume()) <= 0.0]
    if not neg:
        return pos
    groups: List[List[mf.Manifold]] = [[p] for p in pos]
    for n in neg:
        nb = n.bounding_box()
        best_i, best_v = None, None
        for i, p in enumerate(pos):
            pb = p.bounding_box()
            if all(pb[k] <= nb[k] + 1e-3 for k in range(3)) and all(pb[k + 3] >= nb[k + 3] - 1e-3 for k in range(3)):
                v = float(p.volume())
                if best_v is None or v < best_v:
                    best_i, best_v = i, v
        if best_i is not None:
            groups[best_i].append(n)
    out = []
    for g in groups:
        if len(g) == 1:
            out.append(g[0])
            continue
        solid = g[0]
        for n in g[1:]:
            nm = n.to_mesh()
            flipped = mf.Manifold(mf.Mesh(vert_properties=np.array(np.asarray(nm.vert_properties)[:, :3], dtype=np.float32, order="C", copy=True),
                                          tri_verts=np.array(np.asarray(nm.tri_verts)[:, ::-1], dtype=np.uint32, order="C", copy=True)))
            solid = solid - flipped
        out.append(solid)
    return out


def count_shells(m: mf.Manifold) -> int:
    return len(m.decompose())


def mesh_hash(m: mf.Manifold) -> str:
    mesh = m.to_mesh()
    h = hashlib.sha1()
    h.update(np.round(np.asarray(mesh.vert_properties[:, :3], dtype=np.float64), 3).tobytes())
    h.update(np.asarray(mesh.tri_verts, dtype=np.int64).tobytes())
    return h.hexdigest()[:16]


def _yaw_fit(pts2: np.ndarray, bed_xy: Tuple[float, float], brim: float, margin: float,
             step_deg: float = 5.0) -> Tuple[bool, float, float, float, float]:
    """Sweep yaw over [0, 180) on 2-D hull points; return (fits, yaw_deg, w, d, slack)."""
    uw = bed_xy[0] - 2.0 * margin - 2.0 * brim
    ud = bed_xy[1] - 2.0 * margin - 2.0 * brim
    best = (False, 0.0, 1e9, 1e9, -1e9)
    for yaw in np.arange(0.0, 180.0, step_deg):
        a = math.radians(float(yaw))
        c, s = math.cos(a), math.sin(a)
        x = pts2[:, 0] * c - pts2[:, 1] * s
        y = pts2[:, 0] * s + pts2[:, 1] * c
        w, d = float(x.max() - x.min()), float(y.max() - y.min())
        slack = min(uw - w, ud - d)
        if slack > best[4]:
            best = (slack >= 0.0, float(yaw), w, d, slack)
    return best


def _hull_points(tm: trimesh.Trimesh) -> np.ndarray:
    try:
        return np.asarray(tm.convex_hull.vertices, dtype=np.float64)
    except Exception:
        return np.asarray(tm.vertices, dtype=np.float64)


def candidate_normals(tm: trimesh.Trimesh, n_hull: int = 14) -> List[Tuple[np.ndarray, str]]:
    """Downward-facing bed normals: flattest convex-hull facets + world axes + principal axes."""
    out: List[Tuple[np.ndarray, str]] = []
    try:
        hull = tm.convex_hull
        if len(hull.facets):
            order = np.argsort(-hull.facets_area)[:n_hull]
            for i in order:
                out.append((np.asarray(hull.facets_normal[i], float), f"hull_facet_{int(i)}"))
        # Also the largest single hull triangles (smooth hulls have tiny facets)
        order_t = np.argsort(-hull.area_faces)[: max(4, n_hull // 2)]
        for i in order_t:
            out.append((np.asarray(hull.face_normals[i], float), f"hull_tri_{int(i)}"))
    except Exception:
        pass
    for v, nm in (((0, 0, -1), "-Z"), ((0, 0, 1), "+Z"), ((1, 0, 0), "+X"), ((-1, 0, 0), "-X"), ((0, 1, 0), "+Y"), ((0, -1, 0), "-Y")):
        out.append((np.asarray(v, float), f"axis{nm}"))
    try:
        pv = np.asarray(tm.principal_inertia_vectors, float)
        for k in range(3):
            out.append((pv[k], f"pca{k}+"))
            out.append((-pv[k], f"pca{k}-"))
    except Exception:
        pass
    uniq: List[Tuple[np.ndarray, str]] = []
    for n, nm in out:
        nn = n / max(np.linalg.norm(n), 1e-12)
        if all(float(np.dot(nn, u)) < 0.996 for u, _ in uniq):
            uniq.append((nn, nm))
    return uniq


# =============================================================================
# Orientation evaluation
# =============================================================================
@dataclass
class OrientCand:
    R: np.ndarray                      # full rotation incl. yaw (3x3)
    tag: str
    h: float
    z0_area: float
    oh52_pct: float
    support_proxy: float               # normalized support volume proxy (overhang area * height / volume)
    cg_z: float
    tip_angle_deg: float
    audit_tip_ratio: float
    zero_support_ok: bool
    fits: Dict[str, bool] = field(default_factory=dict)
    yaw: Dict[str, float] = field(default_factory=dict)
    footprint: Dict[str, Tuple[float, float]] = field(default_factory=dict)
    heuristic: float = 0.0

    def summary(self) -> Dict[str, Any]:
        return {
            "tag": self.tag, "h": round(self.h, 2), "z0_area_mm2": round(self.z0_area, 1),
            "oh52_pct": round(self.oh52_pct, 2), "support_proxy": round(self.support_proxy, 4),
            "cg_z": round(self.cg_z, 2), "tip_angle_deg": round(self.tip_angle_deg, 2),
            "audit_tip_ratio": round(self.audit_tip_ratio, 2), "zero_support_ok": self.zero_support_ok,
            "fits": self.fits, "footprint": {k: [round(v[0], 1), round(v[1], 1)] for k, v in self.footprint.items()},
            "heuristic": round(self.heuristic, 4),
        }


def evaluate_rotation(tm: trimesh.Trimesh, R: np.ndarray, tag: str,
                      printers: Sequence[kp.PrinterProfile]) -> OrientCand:
    V = tm.vertices @ R.T
    FN = tm.face_normals @ R.T
    zmin = float(V[:, 2].min())
    h = float(V[:, 2].max()) - zmin
    fv_z = V[tm.faces][:, :, 2]
    areas = tm.area_faces
    flat_bot = np.all(fv_z <= zmin + 0.25, axis=1) & (FN[:, 2] < -0.95)
    z0 = float(areas[flat_bot].sum())
    fcz = fv_z.mean(axis=1)
    oh52 = (FN[:, 2] < -0.788) & (fcz > zmin + 0.30)
    oh52_pct = 100.0 * float(areas[oh52].sum()) / max(float(areas.sum()), 1e-6)
    oh45 = (FN[:, 2] < -0.70) & (fcz > zmin + 0.30)
    vol = max(abs(float(tm.volume)), 1.0)
    sup_proxy = float((areas[oh45] * np.abs(FN[oh45, 2]) * (fcz[oh45] - zmin)).sum()) / vol
    cg = np.asarray(tm.center_mass, float) @ R.T
    cg_z = float(cg[2]) - zmin
    low = V[V[:, 2] <= zmin + 0.30]
    tip_angle = 0.0
    tip_ratio = 999.0
    if len(low) >= 3:
        bx = float(low[:, 0].max() - low[:, 0].min())
        by = float(low[:, 1].max() - low[:, 1].min())
        tip_ratio = h / max(min(bx, by), 0.1)
        try:
            from scipy.spatial import ConvexHull
            from shapely.geometry import Point, Polygon

            hh = ConvexHull(low[:, :2])
            poly = Polygon(low[hh.vertices, :2])
            p = Point(float(cg[0]), float(cg[1]))
            dist = float(poly.exterior.distance(p)) * (1.0 if poly.contains(p) else -1.0)
            tip_angle = math.degrees(math.atan2(dist, max(cg_z, 1e-3)))
        except Exception:
            tip_angle = 0.0
    zero_ok = (z0 >= 25.0) and (h <= 12.0 or tip_ratio <= 4.5) and (oh52_pct <= 18.0)
    cand = OrientCand(R=R, tag=tag, h=h, z0_area=z0, oh52_pct=oh52_pct, support_proxy=sup_proxy,
                      cg_z=cg_z, tip_angle_deg=tip_angle, audit_tip_ratio=tip_ratio, zero_support_ok=zero_ok)
    hp = _hull_points(tm) @ R.T
    for pr in printers:
        brim = 0.0 if zero_ok else SUPPORT_BRIM_MM
        ok, yaw, w, d, _ = _yaw_fit(hp[:, :2], pr.bed[:2], brim, pr.edge_margin_mm)
        ok = ok and (h <= pr.bed[2] - 2.0)
        cand.fits[pr.key] = bool(ok)
        cand.yaw[pr.key] = yaw
        cand.footprint[pr.key] = (w, d)
    # Heuristic pre-rank (lower is better): support volume, stability, flat contact, height (time)
    cand.heuristic = (
        12.0 * sup_proxy
        + (0.0 if zero_ok else 1.0)
        + (1.5 if z0 < 25.0 else 0.0)
        + 2.5 * (1.0 - min(max(tip_angle, 0.0) / 35.0, 1.0))
        - 0.6 * min(z0 / 1500.0, 1.0)
        + 0.25 * h / 256.0
    )
    return cand


def orientation_candidates(m: mf.Manifold, printers: Sequence[kp.PrinterProfile], n_hull: int = 14) -> List[OrientCand]:
    tm = m_to_tm(m)
    cands = []
    for n, tag in candidate_normals(tm, n_hull=n_hull):
        R = rot_align(n, (0.0, 0.0, -1.0))
        cands.append(evaluate_rotation(tm, R, tag, printers))
    cands.sort(key=lambda c: c.heuristic)
    return cands


def fits_any_orientation(m_or_pts, printer: kp.PrinterProfile, brim: float = SUPPORT_BRIM_MM) -> bool:
    """Fast hull-only fit feasibility (any candidate normal + yaw sweep), conservatively incl. support brim."""
    if isinstance(m_or_pts, mf.Manifold):
        tm = m_to_tm(m_or_pts)
    else:
        tm = trimesh.convex.convex_hull(np.asarray(m_or_pts, float))
    hp = _hull_points(tm)
    for n, _ in candidate_normals(tm, n_hull=10):
        R = rot_align(n, (0.0, 0.0, -1.0))
        P = hp @ R.T
        h = float(P[:, 2].max() - P[:, 2].min())
        if h > printer.bed[2] - 2.0:
            continue
        ok, *_ = _yaw_fit(P[:, :2], printer.bed[:2], brim, printer.edge_margin_mm, step_deg=5.0)
        if ok:
            return True
    return False


# =============================================================================
# Seam splitter + Goldilocks keys + spine bore
# =============================================================================
@dataclass
class SplitOptions:
    spine_rod_d_mm: float = 0.0          # 0 = off; e.g. 8.0 for an 8 mm steel/carbon rod
    max_depth: int = 10
    n_positions: int = 15
    min_island_mm3: float = 30.0
    key_half_len_mm: float = 14.0
    clamshell: bool = True               # support-aware flat-face clamshell split of high-support pieces
    clamshell_gain: float = 0.5          # accept only if halves' support proxy <= gain * whole-piece proxy
    clamshell_min_proxy: float = 0.03    # skip pieces that already print with ~no support
    clamshell_min_half_mm: float = 5.0   # each half must keep >= this thickness


def _plane_section_polys(tm: trimesh.Trimesh, normal: np.ndarray, origin: np.ndarray):
    sec = tm.section(plane_origin=origin, plane_normal=normal)
    if sec is None:
        return [], None
    try:
        planar, to3d = sec.to_2D()
        polys = [p for p in planar.polygons_full if p.area > 1.0]
    except Exception:
        return [], None
    return polys, to3d


def _band_roughness(tm: trimesh.Trimesh, normal: np.ndarray, pos: float, band: float = 3.0) -> float:
    c = tm.triangles_center @ normal
    sel = np.abs(c - pos) <= band
    if sel.sum() < 6:
        return 0.0
    nd = tm.face_normals[sel] @ normal
    w = tm.area_faces[sel]
    mu = float(np.average(nd, weights=w))
    return float(np.sqrt(np.average((nd - mu) ** 2, weights=w)))


def _key_geometry(af: float, half_len: float, bore_d: float = 0.0) -> Dict[str, Any]:
    k = pa.lego_hidden_dovetail_hex_key(
        across_flats_mm=af, half_length_mm=half_len, axis="z", center=(0.0, 0.0, 0.0),
        bore_through_d_mm=bore_d, chamfer_mm=min(1.2, 0.12 * af),
    )
    return k


def measure_key_clearance(key_local: mf.Manifold, mortise_local: mf.Manifold, half_len: float) -> float:
    """Measured total XY clearance (mortise across-flats - key across-flats) at mid-depth."""
    z = 0.5 * half_len
    ka = float(key_local.slice(z).area())
    ma = float(mortise_local.slice(z).area())
    # Hollow sleeve: add back the bore hole so we compare outer hexes
    hole = sum(-0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))
               for p in key_local.slice(z).to_polygons()
               if 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) < 0)
    ka += max(0.0, hole)
    af_k = math.sqrt(2.0 * ka / math.sqrt(3.0))
    af_m = math.sqrt(2.0 * ma / math.sqrt(3.0))
    return af_m - af_k


def _embed_ok(m: mf.Manifold, cutter: mf.Manifold, tol: float = 0.985) -> bool:
    cv = float(cutter.volume())
    if cv <= 0:
        return False
    inter = float((m ^ cutter).volume())
    return inter >= tol * cv


def _place_keys(piece: mf.Manifold, normal: np.ndarray, pos: float, polys, to3d,
                bore: Optional[Dict[str, Any]], opts: SplitOptions) -> Tuple[mf.Manifold, List[Dict[str, Any]], List[mf.Manifold]]:
    """Return (piece_with_mortises_subtracted, key_records, key_printables)."""
    from shapely.geometry import Point
    from shapely.ops import polylabel

    R = rot_align((0.0, 0.0, 1.0), normal)
    keys: List[Dict[str, Any]] = []
    printables: List[mf.Manifold] = []
    cutters: List[mf.Manifold] = []
    for poly in polys:
        if poly.area < 40.0:
            continue
        bore_d = 0.0
        if bore is not None:
            # Hollow hex sleeve concentric with the spine rod where the rod pierces this seam
            p0 = np.asarray(bore["start_pt"], float)
            p1 = np.asarray(bore["end_pt"], float)
            u = (p1 - p0) / max(np.linalg.norm(p1 - p0), 1e-9)
            den = float(np.dot(u, normal))
            c3 = None
            if abs(den) > 0.3:
                tpar = (pos - float(np.dot(p0, normal))) / den
                c3 = p0 + tpar * u
            if c3 is not None:
                inv = np.linalg.inv(to3d)
                c2 = (inv @ np.append(c3, 1.0))[:2]
                pt = Point(float(c2[0]), float(c2[1]))
                if poly.buffer(1e-6).contains(pt) or poly.convex_hull.contains(pt):
                    r = float(poly.exterior.distance(pt))
                    bore_d = float(bore["bore_diameter_mm"])
                    center2 = c2
                else:
                    c3 = None
            if c3 is None:
                bore_d = 0.0
        sites: List[Tuple[np.ndarray, float]] = []
        if bore_d > 0.0:
            sites = [(center2, r)]
        else:
            pl = polylabel(poly, tolerance=0.25)
            sites.append((np.array([pl.x, pl.y]), float(poly.boundary.distance(pl))))
            if poly.area > 2500.0:
                # Extra interior sites (largest local inradius first) for long / large seams
                minx, miny, maxx, maxy = poly.bounds
                step = max(4.0, math.sqrt(poly.area / 160.0))
                gx, gy = np.meshgrid(np.arange(minx, maxx, step), np.arange(miny, maxy, step))
                inner = poly.buffer(-(KEY_WALL_MM + 2.5))
                pts = [Point(float(x), float(y)) for x, y in zip(gx.ravel(), gy.ravel())]
                pts = [p for p in pts if not inner.is_empty and inner.contains(p)]
                cand = sorted(((np.array([p.x, p.y]), float(poly.boundary.distance(p))) for p in pts), key=lambda s: -s[1])
                sites.extend(cand[:60])
        max_keys = 1 if (bore_d > 0.0 or poly.area < 2500.0) else (2 if poly.area < 9000.0 else 3)
        placed_here: List[Tuple[np.ndarray, float]] = []
        for center2, r in sites:
            if len(placed_here) >= max_keys:
                break
            af = min(MAX_KEY_AF_MM, 2.0 * math.cos(math.radians(30.0)) * (r - KEY_WALL_MM - 0.15))
            if bore_d > 0.0:
                af = min(af, bore_d + 10.0)
                if af < bore_d + 4.0:
                    continue
            if af < MIN_KEY_AF_MM:
                continue
            if any(np.linalg.norm(center2 - c0) < 1.6 * (af + a0) for c0, a0 in placed_here):
                continue
            c3 = (to3d @ np.array([center2[0], center2[1], 0.0, 1.0]))[:3]
            half_len = min(opts.key_half_len_mm, max(5.0, 1.25 * af))
            for _ in range(4):
                kg = _key_geometry(af, half_len, bore_d)
                M = np.zeros((3, 4))
                M[:3, :3] = R
                M[:3, 3] = c3
                mort_w = kg["mortise_cutter"].transform(M.tolist())
                if bore_d > 0.0:
                    # The rod channel is already empty inside the mortise -> discount its volume
                    cv = max(float(mort_w.volume()), 1e-6)
                    chan = math.pi * (0.5 * bore_d) ** 2 * 2.0 * (half_len + 0.3)
                    ok = _embed_ok(piece, mort_w, tol=0.985 * max(0.0, cv - chan) / cv)
                else:
                    ok = _embed_ok(piece, mort_w)
                if ok:
                    clr = measure_key_clearance(kg["key_world"], kg["mortise_cutter"], half_len)
                    cutters.append(mort_w)
                    printables.append(kg["key_local_printable"])
                    keys.append({
                        "center": [round(float(x), 2) for x in c3],
                        "normal": [round(float(x), 4) for x in normal],
                        "across_flats_mm": round(af, 2),
                        "half_length_mm": round(half_len, 2),
                        "bore_through_d_mm": round(bore_d, 2),
                        "measured_clearance_mm": round(clr, 3),
                        "spec_clearance_mm": kg["specs"]["total_xy_clearance_mm"],
                    })
                    placed_here.append((center2, af))
                    break
                af *= 0.85
                half_len *= 0.85
                if af < MIN_KEY_AF_MM or (bore_d > 0.0 and af < bore_d + 4.0):
                    break
    if cutters:
        piece = piece - mf.Manifold.batch_boolean(cutters, mf.OpType.Add)
    return piece, keys, printables


def _split_candidates(tm: trimesh.Trimesh, printer: kp.PrinterProfile, opts: SplitOptions,
                      forbidden: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    V = tm.vertices
    dirs: List[np.ndarray] = []
    try:
        pv = np.asarray(tm.principal_inertia_vectors, float)
        dirs.extend([pv[k] for k in range(3)])
    except Exception:
        pass
    dirs.extend([np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])])
    uniq: List[np.ndarray] = []
    for d in dirs:
        d = d / np.linalg.norm(d)
        if all(abs(float(np.dot(d, u))) < 0.985 for u in uniq):
            uniq.append(d)
    centroid = V.mean(axis=0)
    out = []
    for d in uniq:
        t = V @ d
        tmin, tmax = float(t.min()), float(t.max())
        L = tmax - tmin
        if L < 20.0:
            continue
        for frac in np.linspace(0.18, 0.82, opts.n_positions):
            pos = tmin + float(frac) * L
            # Never cut through an existing mortise / key channel
            bad = False
            for fz in forbidden:
                c = np.asarray(fz["center"], float)
                if abs(float(np.dot(c, d)) - pos) < fz["half_length_mm"] + 3.0 and abs(float(np.dot(np.asarray(fz["normal"]), d))) > 0.2:
                    bad = True
                    break
            if bad:
                continue
            origin = centroid + d * (pos - float(np.dot(centroid, d)))
            polys, to3d = _plane_section_polys(tm, d, origin)
            if not polys:
                continue
            area = float(sum(p.area for p in polys))
            perim = float(sum(p.length for p in polys))
            rough = _band_roughness(tm, d, pos)
            lo = V[t <= pos]
            hi = V[t >= pos]
            sec_pts = []
            for p in polys:
                xy = np.asarray(p.exterior.coords)
                sec_pts.append((to3d @ np.column_stack([xy, np.zeros(len(xy)), np.ones(len(xy))]).T).T[:, :3])
            sp = np.vstack(sec_pts) if sec_pts else np.zeros((0, 3))
            try:
                fit_lo = fits_any_orientation(np.vstack([lo, sp]), printer)
                fit_hi = fits_any_orientation(np.vstack([hi, sp]), printer)
            except Exception:
                fit_lo = fit_hi = False
            out.append({
                "normal": d, "pos": pos, "origin": origin, "area": area, "perimeter": perim,
                "roughness": rough, "n_comp": len(polys), "fit_lo": fit_lo, "fit_hi": fit_hi,
                "balance": abs(float(frac) - 0.5), "polys": polys, "to3d": to3d,
            })
    if not out:
        return out
    pmax = max(c["perimeter"] for c in out)
    rmax = max(max(c["roughness"] for c in out), 1e-6)
    for c in out:
        c["perim_norm"] = c["perimeter"] / max(pmax, 1e-6)
        c["rough_norm"] = c["roughness"] / rmax
        c["score"] = (
            3.0 * (int(c["fit_lo"]) + int(c["fit_hi"]))
            - 2.0 * c["perim_norm"]
            - 1.5 * c["rough_norm"]
            - 1.2 * c["balance"]
            - 0.6 * (c["n_comp"] - 1)
        )
    out.sort(key=lambda c: -c["score"])
    return out


def maybe_spine_bore(m: mf.Manifold, opts: SplitOptions) -> Tuple[mf.Manifold, Optional[Dict[str, Any]]]:
    if opts.spine_rod_d_mm <= 0.0:
        return m, None
    tm = m_to_tm(m)
    pv = np.asarray(tm.principal_inertia_vectors, float)
    V = tm.vertices
    # Long axis = largest projected extent
    exts = [float((V @ pv[k]).max() - (V @ pv[k]).min()) for k in range(3)]
    k = int(np.argmax(exts))
    srt = sorted(exts)
    if exts[k] / max(srt[1], 1e-6) < 3.0:
        return m, None
    u = pv[k]
    c = np.asarray(tm.bounds.mean(axis=0), float)
    t = V @ u
    p0 = c + u * (float(t.min()) - float(np.dot(c, u)) + 14.0)
    p1 = c + u * (float(t.max()) - float(np.dot(c, u)) - 14.0)
    info = pa.lego_spine_rod_bore(m, tuple(p0), tuple(p1), rod_diameter_mm=opts.spine_rod_d_mm,
                                  radial_clearance_mm=0.22, min_wall_mm=1.6)
    if not info["wall_ok"]:
        return m, {"applied": False, **{k2: v for k2, v in info.items() if k2 != "cutter"}}
    rec = {"applied": True, **{k2: v for k2, v in info.items() if k2 not in ("cutter", "samples")}}
    return m - info["cutter"], rec


def _best_fit_proxy(m: mf.Manifold, printer: kp.PrinterProfile) -> Optional[OrientCand]:
    cs = [c for c in orientation_candidates(m, [printer]) if c.fits.get(printer.key)]
    if not cs:
        return None
    return min(cs, key=lambda c: c.heuristic)


def clamshell_split(piece: mf.Manifold, printer: kp.PrinterProfile, opts: SplitOptions) -> Optional[Dict[str, Any]]:
    """
    Support-aware clamshell: cut a high-support piece through its thinnest principal axis so each
    half lies on a dead-flat cut face (zero-support relief halves), keyed with Goldilocks hex keys.
    Accepted only when the halves' summed support-volume proxy beats the whole piece by `clamshell_gain`.
    """
    base = _best_fit_proxy(piece, printer)
    if base is None:
        return None
    vol = abs(float(piece.volume()))
    base_sup = base.support_proxy * vol
    if base.support_proxy < opts.clamshell_min_proxy and base.zero_support_ok:
        return None
    tm = m_to_tm(piece)
    pv = np.asarray(tm.principal_inertia_vectors, float)
    V = tm.vertices
    exts = [float((V @ pv[k]).max() - (V @ pv[k]).min()) for k in range(3)]
    best = None
    for k in np.argsort(exts)[:2]:
        d = pv[int(k)] / np.linalg.norm(pv[int(k)])
        t = V @ d
        tmin, tmax = float(t.min()), float(t.max())
        if tmax - tmin < 2.0 * opts.clamshell_min_half_mm:
            continue
        centroid = V.mean(axis=0)
        for frac in (0.5, 0.42, 0.58, 0.35, 0.65):
            pos = tmin + frac * (tmax - tmin)
            if pos - tmin < opts.clamshell_min_half_mm or tmax - pos < opts.clamshell_min_half_mm:
                continue
            a, b = piece.split_by_plane(d.tolist(), float(pos))
            isl = [x for side in (a, b) for x in solid_islands(side) if abs(float(x.volume())) >= opts.min_island_mm3]
            if len(isl) < 2 or len(isl) > 6:
                continue
            tot = 0.0
            ok = True
            all_zero = True
            for x in isl:
                c = _best_fit_proxy(x, printer)
                if c is None:
                    ok = False
                    break
                tot += c.support_proxy * abs(float(x.volume()))
                all_zero = all_zero and c.zero_support_ok
            if not ok:
                continue
            better = tot <= opts.clamshell_gain * base_sup or (all_zero and not base.zero_support_ok and tot <= 1.5 * base_sup + 0.02 * vol)
            if better and (best is None or tot < best["tot"]):
                best = {"normal": d, "pos": pos, "tot": tot, "frac": frac}
    if best is None:
        return None
    d, pos = best["normal"], best["pos"]
    origin = V.mean(axis=0) + d * (pos - float(np.dot(V.mean(axis=0), d)))
    polys, to3d = _plane_section_polys(tm, d, origin)
    keys: List[Dict[str, Any]] = []
    kparts: List[mf.Manifold] = []
    whole = piece
    if polys:
        whole, keys, kparts = _place_keys(piece, d, pos, polys, to3d, None, opts)
    a, b = whole.split_by_plane(d.tolist(), float(pos))
    pieces = [x for side in (b, a) for x in solid_islands(side) if abs(float(x.volume())) >= opts.min_island_mm3]
    perim = float(sum(p.length for p in polys)) if polys else 0.0
    seam = {
        "kind": "clamshell", "normal": [round(float(x), 4) for x in d], "pos_mm": round(float(pos), 2),
        "area_mm2": round(float(sum(p.area for p in polys)) if polys else 0.0, 1), "perimeter_mm": round(perim, 1),
        "perim_min_fit": round(perim, 1), "roughness": round(_band_roughness(tm, d, pos), 4),
        "n_comp": len(polys), "keys": len(keys), "support_proxy_before": round(base_sup / vol, 4),
        "support_proxy_after": round(best["tot"] / vol, 4),
    }
    return {"pieces": pieces, "keys": keys, "key_parts": kparts, "seam": seam}


def split_to_fit(m: mf.Manifold, printer: kp.PrinterProfile, opts: Optional[SplitOptions] = None,
                 bore: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Recursively split `m` until every piece fits `printer` in some orientation."""
    opts = opts or SplitOptions()
    pieces: List[mf.Manifold] = []
    keys: List[Dict[str, Any]] = []
    key_parts: List[mf.Manifold] = []
    seams: List[Dict[str, Any]] = []
    dropped: List[float] = []

    def rec(piece: mf.Manifold, depth: int) -> None:
        if fits_any_orientation(piece, printer) or depth >= opts.max_depth:
            pieces.append(piece)
            return
        tm = m_to_tm(piece)
        cands = _split_candidates(tm, printer, opts, keys)
        if not cands:
            pieces.append(piece)
            return
        best = cands[0]
        d, pos = best["normal"], best["pos"]
        pos_side, neg_side = piece.split_by_plane(d.tolist(), float(pos))
        bore_ok = bore if (bore and bore.get("applied")) else None
        # Keys: mortise must be subtracted from BOTH sides -> subtract from the whole piece first
        whole, krecs, kprint = _place_keys(piece, d, pos, best["polys"], best["to3d"], bore_ok, opts)
        if krecs:
            pos_side, neg_side = whole.split_by_plane(d.tolist(), float(pos))
        keys.extend(krecs)
        key_parts.extend(kprint)
        best_fit = int(best["fit_lo"]) + int(best["fit_hi"])
        perim_min_fit = min(c["perimeter"] for c in cands if int(c["fit_lo"]) + int(c["fit_hi"]) >= best_fit)
        seams.append({
            "normal": [round(float(x), 4) for x in d], "pos_mm": round(float(pos), 2),
            "area_mm2": round(best["area"], 1), "perimeter_mm": round(best["perimeter"], 1),
            "perim_min_fit": round(perim_min_fit, 1),
            "perim_norm": round(best["perim_norm"], 3), "roughness": round(best["roughness"], 4),
            "rough_norm": round(best["rough_norm"], 3), "n_comp": best["n_comp"],
            "keys": len(krecs), "score": round(best["score"], 3), "depth": depth,
        })
        for side in (neg_side, pos_side):
            for isl in solid_islands(side):
                v = abs(float(isl.volume()))
                if v < opts.min_island_mm3:
                    dropped.append(round(v, 2))
                    continue
                rec(isl, depth + 1)

    for isl in solid_islands(m):
        if abs(float(isl.volume())) >= opts.min_island_mm3:
            rec(isl, 0)
    return {"pieces": pieces, "keys": keys, "key_parts": key_parts, "seams": seams, "dropped_islands_mm3": dropped}


# =============================================================================
# Slicer-in-the-loop ranking
# =============================================================================
class SliceCache:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.data: Dict[str, Any] = {}
        if self.path.is_file():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                self.data = {}

    def get(self, k: str):
        return self.data.get(k)

    def put(self, k: str, v: Any) -> None:
        self.data[k] = v
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data), encoding="utf-8")
        tmp.replace(self.path)


def _oriented(m: mf.Manifold, cand: OrientCand, printer_key: str) -> mf.Manifold:
    R = rot_z(cand.yaw.get(printer_key, 0.0)) @ cand.R
    return ground_center(apply_rot(m, R))


def fit_brim(overrides: Dict[str, str], w: float, d: float, printer: kp.PrinterProfile) -> Dict[str, str]:
    """Shrink (or drop) the brim so footprint + brim always fits the usable bed."""
    ov = dict(overrides)
    if ov.get("brim_type", "no_brim") == "no_brim":
        return ov
    brim = float(ov.get("brim_width", "0") or 0.0)
    uw = printer.bed[0] - 2.0 * printer.edge_margin_mm
    ud = printer.bed[1] - 2.0 * printer.edge_margin_mm
    room = 0.5 * min(uw - w, ud - d) - 0.05
    if brim <= room:
        return ov
    nb = math.floor(max(0.0, room))
    if nb < 1:
        ov["brim_type"] = "no_brim"
        ov.pop("brim_width", None)
    else:
        ov["brim_width"] = str(int(nb))
    return ov


def slice_single(m_oriented: mf.Manifold, printer: kp.PrinterProfile, overrides: Dict[str, str],
                 work: Path, cache: SliceCache, label: str) -> Dict[str, Any]:
    """Slice one oriented part alone on a plate (cached by mesh hash + printer + overrides)."""
    hk = f"{mesh_hash(m_oriented)}|{printer.key}|{json.dumps(overrides, sort_keys=True)}"
    hit = cache.get(hk)
    if hit is not None:
        return hit
    work.mkdir(parents=True, exist_ok=True)
    stl = work / f"{label}.stl"
    # Slicer proxy: tolerance-bounded simplification of heavy meshes (support / time telemetry is
    # insensitive to sub-0.05 mm facet detail, Bambu CLI wall time scales with triangle count)
    if int(m_oriented.num_tri()) > PROXY_MAX_TRIS:
        prox = m_oriented.simplify(PROXY_TOL_MM)
        if prox.status() == mf.Error.NoError and int(prox.num_tri()) > 100:
            m_oriented = prox.translate([0.0, 0.0, -float(prox.bounding_box()[2])])
    export_watertight_stl(m_oriented, stl, keep_largest_island=True, ground_z=True)
    bb = m_oriented.bounding_box()
    overrides = fit_brim(overrides, float(bb[3] - bb[0]), float(bb[4] - bb[1]), printer)
    brim = float(overrides.get("brim_width", "0")) if overrides.get("brim_type", "no_brim") != "no_brim" else 0.0
    item = {"name": label, "stl": str(stl), "w": float(bb[3] - bb[0]), "d": float(bb[4] - bb[1]), "brim": brim,
            "overrides": overrides}
    plates = kp.shelf_pack([item], printer)
    tmf = work / f"{label}_{printer.key}.3mf"
    kp.pack_kit_3mf(plates, printer, tmf, label)
    tm = m_to_tm(m_oriented)
    cg = np.asarray(tm.center_mass, float)
    tb = tm.bounds
    res = gt.slice_3mf(tmf, bed_mm=printer.bed[:2], timeout=180, retries=1,
                       object_cg={label: (cg[0] - tb[0][0], cg[1] - tb[0][1], cg[2] - tb[0][2])})
    pl = res["plates"][0] if res.get("plates") else {}
    out = {
        "ok": bool(res.get("ok")),
        "warnings": [w["warning_message"] for w in res.get("warnings", [])],
        "print_time_min": pl.get("print_time_min", 0.0),
        "filament_g": pl.get("filament_g", 0.0),
        "support_g": pl.get("support_g", 0.0),
        "support_pct": pl.get("support_pct", 0.0),
        "first_layer_area_mm2": pl.get("first_layer_area_mm2", 0.0),
        "stability": (pl.get("stability") or [{}])[0],
    }
    cache.put(hk, out)
    for f in (stl, tmf):
        try:
            f.unlink()
        except OSError:
            pass
    return out


def _real_cost(sl: Dict[str, Any], cand: OrientCand, t_ref: float) -> float:
    warn = 1.0 if sl.get("warnings") else 0.0
    sup = float(sl.get("support_pct", 0.0)) / 100.0
    tmin = float(sl.get("print_time_min", 0.0)) / max(t_ref, 1e-6)
    ang = float((sl.get("stability") or {}).get("tip_angle_deg", cand.tip_angle_deg))
    return 50.0 * warn + 6.0 * sup + 1.0 * tmin + 1.5 * (1.0 - min(max(ang, 0.0) / 35.0, 1.0))


def _zs_brim_needed(c: OrientCand, printer: kp.PrinterProfile) -> bool:
    """5 mm adhesion brim for small-contact / tall zero-support parts, only if it still fits the bed."""
    if not (c.z0_area < 150.0 or c.audit_tip_ratio > 3.0):
        return False
    w, d = c.footprint.get(printer.key, (1e9, 1e9))
    u = min(printer.bed[0], printer.bed[1]) - 2.0 * printer.edge_margin_mm - 10.0
    return w <= u and d <= u


def naive_baseline_orientation(m: mf.Manifold, printer: kp.PrinterProfile) -> Optional[OrientCand]:
    """As-modeled drop-on-bed orientation (identity + yaw), else first fitting world axis."""
    tm = m_to_tm(m)
    for v, nm in (((0, 0, -1), "-Z"), ((0, 0, 1), "+Z"), ((-1, 0, 0), "-X"), ((1, 0, 0), "+X"), ((0, -1, 0), "-Y"), ((0, 1, 0), "+Y")):
        R = rot_align(v, (0.0, 0.0, -1.0))
        c = evaluate_rotation(tm, R, f"naive{nm}", [printer])
        # baseline always measured with supports ON (brim 8) -> refit with brim
        hp = _hull_points(tm) @ R.T
        ok, yaw, w, d, _ = _yaw_fit(hp[:, :2], printer.bed[:2], SUPPORT_BRIM_MM, printer.edge_margin_mm)
        if ok and c.h <= printer.bed[2] - 2.0:
            c.fits[printer.key] = True
            c.yaw[printer.key] = yaw
            c.footprint[printer.key] = (w, d)
            return c
    return None


def choose_orientation(m: mf.Manifold, printer: kp.PrinterProfile, work: Path, cache: SliceCache,
                       label: str, top_k: int = 2, measure_baseline: bool = True) -> Dict[str, Any]:
    cands = [c for c in orientation_candidates(m, [printer]) if c.fits.get(printer.key)]
    if not cands:
        raise ValueError(f"{label}: no orientation fits {printer.key}")
    # Re-check fit with brim for supported candidates is already embedded in evaluate_rotation.
    sliced = []
    fast = None
    c0 = cands[0]
    if c0.zero_support_ok and c0.support_proxy < FAST_PATH_PROXY:
        # Zero-support fast path: the heuristic winner is flat & overhang-free -> prove it directly
        mo = _oriented(m, c0, printer.key)
        brim_needed = _zs_brim_needed(c0, printer)
        ov = dict(kp.ZERO_SUPPORT_BRIM_OVERRIDES if brim_needed else kp.ZERO_SUPPORT_OVERRIDES)
        v = slice_single(mo, printer, ov, work, cache, f"{label}_zs")
        if v.get("ok") and not v.get("warnings"):
            fast = (c0, v, ov, brim_needed)
    if fast is not None:
        best_c, best_sl, overrides, brim_needed = fast
        baseline = None
        if measure_baseline:
            bc = naive_baseline_orientation(m, printer)
            if bc is not None:
                baseline = slice_single(_oriented(m, bc, printer.key), printer, dict(kp.SUPPORTED_OVERRIDES), work, cache, f"{label}_base")
                baseline = {**baseline, "tag": bc.tag}
        return {
            "manifold": _oriented(m, best_c, printer.key), "cand": best_c,
            "preset": "zero_support_brim" if brim_needed else "zero_support", "overrides": overrides,
            "slice_supported": {**best_sl, "support_g": 0.0, "support_pct": 0.0}, "slice_zero_support": best_sl,
            "baseline": baseline,
            "ranked": [{"tag": best_c.tag, "heuristic": round(best_c.heuristic, 4), "real_cost": None, "support_g": 0.0,
                        "print_time_min": best_sl.get("print_time_min"), "warnings": best_sl.get("warnings"), "fast_path": True}],
            "n_candidates": len(cands),
        }
    for i, c in enumerate(cands[: max(1, top_k)]):
        mo = _oriented(m, c, printer.key)
        sl = slice_single(mo, printer, dict(kp.SUPPORTED_OVERRIDES), work, cache, f"{label}_c{i}")
        sliced.append((c, sl))
    t_ref = max(min(float(s.get("print_time_min", 0.0)) for _, s in sliced), 1e-3)
    sliced.sort(key=lambda cs: _real_cost(cs[1], cs[0], t_ref))
    best_c, best_sl = sliced[0]
    m_best = _oriented(m, best_c, printer.key)
    preset = "supported"
    overrides = dict(kp.SUPPORTED_OVERRIDES)
    verify = None
    # Zero-support-first policy: any audit-legal (z0 >= 25 mm2, tip <= 4.5, oh52 <= 18 %) candidate
    # that Bambu proves free of floating regions WITHOUT supports beats a supported print.
    attempts = 0
    for c, s in sliced:
        if not c.zero_support_ok or attempts >= 2:
            continue
        attempts += 1
        mc = _oriented(m, c, printer.key)
        brim_needed = _zs_brim_needed(c, printer)
        ov = dict(kp.ZERO_SUPPORT_BRIM_OVERRIDES if brim_needed else kp.ZERO_SUPPORT_OVERRIDES)
        v = slice_single(mc, printer, ov, work, cache, f"{label}_zs{attempts}")
        if v.get("ok") and not v.get("warnings"):
            best_c, best_sl, m_best, verify = c, s, mc, v
            preset = "zero_support_brim" if brim_needed else "zero_support"
            overrides = ov
            break
        verify = v
    if preset == "supported" and attempts == 0:
        zc = next((c for c in cands[top_k:] if c.zero_support_ok), None)
        if zc is not None:
            mc = _oriented(m, zc, printer.key)
            brim_needed = _zs_brim_needed(zc, printer)
            ov = dict(kp.ZERO_SUPPORT_BRIM_OVERRIDES if brim_needed else kp.ZERO_SUPPORT_OVERRIDES)
            v = slice_single(mc, printer, ov, work, cache, f"{label}_zsx")
            verify = v
            if v.get("ok") and not v.get("warnings"):
                best_c, m_best = zc, mc
                best_sl = {**v, "support_g": 0.0, "support_pct": 0.0}
                preset = "zero_support_brim" if brim_needed else "zero_support"
                overrides = ov
    baseline = None
    if measure_baseline:
        bc = naive_baseline_orientation(m, printer)
        if bc is not None:
            baseline = slice_single(_oriented(m, bc, printer.key), printer, dict(kp.SUPPORTED_OVERRIDES), work, cache, f"{label}_base")
            baseline = {**baseline, "tag": bc.tag}
    return {
        "manifold": m_best,
        "cand": best_c,
        "preset": preset,
        "overrides": overrides,
        "slice_supported": best_sl,
        "slice_zero_support": verify,
        "baseline": baseline,
        "ranked": [{"tag": c.tag, "heuristic": round(c.heuristic, 4), "real_cost": round(_real_cost(s, c, t_ref), 4),
                    "support_g": s.get("support_g"), "print_time_min": s.get("print_time_min"),
                    "warnings": s.get("warnings")} for c, s in sliced],
        "n_candidates": len(cands),
    }


# =============================================================================
# Top-level compiler
# =============================================================================
def _export_final(m: mf.Manifold, path: Path) -> Dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    export_watertight_stl(m, path, keep_largest_island=True, ground_z=True, max_tris=350_000)
    topo = audit_stl_watertight(path)
    tmf = trimesh.load_mesh(str(path), force="mesh", process=True)
    return {
        "stl": str(path),
        "open_edges": int(topo["open_edges"]),
        "nonmanifold_edges": int(topo["nonmanifold_edges"]),
        "islands": int(len(tmf.split(only_watertight=False))),
        "watertight": bool(topo["is_closed_manifold"]) and int(topo["open_edges"]) == 0 and int(topo["nonmanifold_edges"]) == 0,
        "extents_mm": [round(float(x), 2) for x in tmf.extents],
        "triangles": int(topo["triangles"]),
    }


def compile_printer_kit(m: mf.Manifold, name: str, printer: kp.PrinterProfile, out_dir: Path,
                        opts: Optional[SplitOptions] = None, top_k: int = 2, cache: Optional[SliceCache] = None,
                        bore: Optional[Dict[str, Any]] = None, measure_baseline: bool = True) -> Dict[str, Any]:
    opts = opts or SplitOptions()
    out_dir = Path(out_dir)
    stl_dir = out_dir / f"{printer.key}_stl"
    work = out_dir / "_work"
    cache = cache or SliceCache(DEFAULT_STAGING / "slice_cache.json")
    t0 = time.time()
    _heartbeat(f"{name}_{printer.key}", "splitting")
    split = split_to_fit(m, printer, opts, bore=bore)
    if opts.clamshell:
        _heartbeat(f"{name}_{printer.key}", "clamshell search")
        new_pieces: List[mf.Manifold] = []
        for piece in split["pieces"]:
            cl = None
            try:
                cl = clamshell_split(piece, printer, opts)
            except Exception:
                cl = None
            if cl and cl["pieces"]:
                new_pieces.extend(cl["pieces"])
                split["keys"].extend(cl["keys"])
                split["key_parts"].extend(cl["key_parts"])
                split["seams"].append(cl["seam"])
            else:
                new_pieces.append(piece)
        split["pieces"] = new_pieces
    items: List[Dict[str, Any]] = []
    parts: List[Dict[str, Any]] = []
    for i, piece in enumerate(split["pieces"], 1):
        if count_shells(piece) > 1:
            # Piece still encloses a blind cavity (no seam opened it) -> keep solid outer shell
            piece = max((c for c in piece.decompose()), key=lambda c: float(c.volume()))
        lbl = f"{name}_{printer.key}_P{i:02d}"
        _heartbeat(f"{name}_{printer.key}", f"orient {lbl}")
        ch = choose_orientation(piece, printer, work, cache, lbl, top_k=top_k, measure_baseline=measure_baseline)
        bb0 = ch["manifold"].bounding_box()
        ch["overrides"] = fit_brim(ch["overrides"], float(bb0[3] - bb0[0]), float(bb0[4] - bb0[1]), printer)
        meta = _export_final(ch["manifold"], stl_dir / f"{lbl}.stl")
        bb = ch["manifold"].bounding_box()
        brim = float(ch["overrides"].get("brim_width", "0")) if ch["overrides"].get("brim_type", "no_brim") != "no_brim" else 0.0
        tm = m_to_tm(ch["manifold"])
        cg = np.asarray(tm.center_mass, float)
        items.append({"name": lbl, "stl": meta["stl"], "w": float(bb[3] - bb[0]), "d": float(bb[4] - bb[1]),
                      "brim": brim, "overrides": ch["overrides"],
                      "cg_rel": (cg[0] - bb[0], cg[1] - bb[1], cg[2] - bb[2])})
        parts.append({
            "name": lbl, "kind": "piece", **meta, "preset": ch["preset"], "orientation": ch["cand"].summary(),
            "slice_supported": ch["slice_supported"], "slice_zero_support": ch["slice_zero_support"],
            "baseline": ch["baseline"], "ranked": ch["ranked"], "n_candidates": ch["n_candidates"],
        })
    for j, kpart in enumerate(split["key_parts"], 1):
        lbl = f"{name}_{printer.key}_K{j:02d}"
        km = ground_center(kpart)
        meta = _export_final(km, stl_dir / f"{lbl}.stl")
        bb = km.bounding_box()
        tm = m_to_tm(km)
        cg = np.asarray(tm.center_mass, float)
        items.append({"name": lbl, "stl": meta["stl"], "w": float(bb[3] - bb[0]), "d": float(bb[4] - bb[1]),
                      "brim": 0.0, "overrides": dict(kp.ZERO_SUPPORT_OVERRIDES),
                      "cg_rel": (cg[0] - bb[0], cg[1] - bb[1], cg[2] - bb[2])})
        parts.append({"name": lbl, "kind": "key", **meta, "preset": "zero_support"})
    _heartbeat(f"{name}_{printer.key}", "packing")
    for it in items:
        it["pad"] = 5.0 if str(it["overrides"].get("enable_support", "0")) == "1" else 1.0
    # Closed-loop packing: escalate clearance (then 1 part / plate) if Bambu reports G-code conflicts
    attempts_log = []
    for gap, solo in ((6.0, False), (16.0, False), (6.0, True)):
        plates = kp.shelf_pack(items, printer, gap_mm=gap, one_per_plate=solo)
        for old in out_dir.glob(f"{name}_{printer.key}_*Plate.3mf"):
            try:
                old.unlink()
            except OSError:
                pass
        tmf = out_dir / f"{name}_{printer.key}_{len(plates)}Plate.3mf"
        kp.pack_kit_3mf(plates, printer, tmf, f"{name} {printer.key}")
        audit = kp.audit_kit(tmf)
        _heartbeat(f"{name}_{printer.key}", f"kit slice gap={gap} solo={solo}")
        tele = gt.slice_3mf(tmf, bed_mm=printer.bed[:2], object_cg={it["name"]: it["cg_rel"] for it in items})
        conflict = any("conflict" in (w.get("warning_message") or "").lower() for w in tele.get("warnings", []))
        attempts_log.append({"gap_mm": gap, "one_per_plate": solo, "plates": len(plates), "conflict": conflict,
                             "rc": tele.get("return_code")})
        if not conflict and tele.get("return_code") == 0:
            break
    tele_clean = {k: v for k, v in tele.items() if k != "file"}
    tele_clean["pack_attempts"] = attempts_log
    return {
        "printer": printer.key,
        "process": printer.process,
        "printer_settings": kp.read_3mf_printer(tmf),
        "3mf": str(tmf),
        "plates": len(plates),
        "parts": parts,
        "seams": split["seams"],
        "keys": split["keys"],
        "dropped_islands_mm3": split["dropped_islands_mm3"],
        "audit": {"passed": audit["passed"], "failures": audit["failures"]},
        "telemetry": tele_clean,
        "wall_s": round(time.time() - t0, 1),
    }


def compile_kits(stl_path_or_manifold, name: str, out_dir: Path, printers: Sequence[str] = ("P2S", "A1M"),
                 opts: Optional[SplitOptions] = None, top_k: int = 2, measure_baseline: bool = True) -> Dict[str, Any]:
    """Compile verified dual-printer `.3mf` kits + JSON telemetry report for one input."""
    opts = opts or SplitOptions()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    m = stl_path_or_manifold if isinstance(stl_path_or_manifold, mf.Manifold) else load_part(Path(stl_path_or_manifold))
    m, bore = maybe_spine_bore(m, opts) if not fits_any_orientation(m, kp.PRINTERS["P2S"]) else (m, None)
    cache = SliceCache(DEFAULT_STAGING / "slice_cache.json")
    report: Dict[str, Any] = {"name": name, "input_volume_cm3": round(abs(float(m.volume())) / 1000.0, 2),
                              "spine_bore": bore, "kits": {}}
    for pk in printers:
        report["kits"][pk] = compile_printer_kit(m, name, kp.PRINTERS[pk], out_dir, opts, top_k, cache, bore, measure_baseline)
    (out_dir / f"{name}_printcraft_report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="PrintCraft dual-printer slicer-in-the-loop .3mf compiler")
    ap.add_argument("stl", type=Path)
    ap.add_argument("--name", default=None)
    ap.add_argument("--out", type=Path, default=DEFAULT_STAGING / "cli_out")
    ap.add_argument("--printers", default="P2S,A1M")
    ap.add_argument("--spine-rod", type=float, default=0.0)
    ap.add_argument("--top-k", type=int, default=2)
    a = ap.parse_args(argv)
    rep = compile_kits(a.stl, a.name or a.stl.stem, a.out, a.printers.split(","), SplitOptions(spine_rod_d_mm=a.spine_rod), a.top_k)
    for pk, k in rep["kits"].items():
        print(pk, k["3mf"], "plates", k["plates"], "audit", k["audit"]["passed"], "warnings", k["telemetry"].get("warnings"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
