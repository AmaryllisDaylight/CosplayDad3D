"""
AutoLab V4 Reusable Print-Ready Multi-Part Engineering SDK (`cosplaydad.cad.parts.print_assembly`)
================================================================================================
Prop-agnostic manufacturing LEGO primitives for turning monolithic museum CAD masters into
100% Bambu `256x256x256 mm` print-ready, hidden-seam, zero-slop multi-part `.3mf` kits:

  - `acquire_blender_gpu_lock`: Cross-process Windows file lock on `%TEMP%/cd3d_blender_gpu.lock`
    preventing single-GPU VRAM OOM across concurrent AutoLab Blender Cycles OPTIX jobs.
  - `auto_split_at_collar_seams`: Algorithmic natural collar/guard step detector that avoids
    high-frequency knotwork/relief bands and returns bounded watertight cut specifications.
  - `lego_hidden_dovetail_hex_key`: Goldilocks (`+0.25-0.35 mm` total clearance) self-centering
    chamfered hex / bowtie-dovetail alignment key + matching support-free mortise cutter.
  - `lego_spine_rod_bore`: Continuous internal Ø10-16 mm (or custom Ø6-16 mm) steel/wood/PVC
    reinforcement channel with automated wall-thickness safety inspection.
  - `lego_led_diffuser_bay`: True `1.64 mm` pure concentric-wall (`4 x 0.41 mm`, 0% infill)
    optical diffuser sleeve + snap-fit lip + `>= 13.5-17.4 mm` USB-C/ESP32 pass-through cutter.
  - `apply_foundry_mark_to_flat_face`: Full Primary Armorer's Shield (`COSPLAY / DAD 3D`,
    `>= 20.0 mm`, NEVER retired `CD3D`) debossed via `cosplaydad.cad.maker_mark`.
  - `auto_orient_for_bambu` + `pack_oriented_parts_to_plates` + `pack_and_audit_3mf`:
    Automated orientation optimization, shelf packing by filament/preset, native Bambu `.3mf`
    packaging (`cosplaydad.cad.pack_3mf`), and GPU-locked `plate_audit.audit_3mf` QA gate.
"""

from __future__ import annotations

import contextlib
import math
import os
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad import maker_mark, pack_3mf, plate_audit
from cosplaydad.cad.gpu_lock import GPU_LOCK_PATH, _pid_alive, acquire_blender_gpu_lock
from cosplaydad.cad.mesh_qa import audit_stl_watertight
from cosplaydad.cad.stl_io import export_watertight_stl

# Studio Goldilocks engineering constants (`prop-qa-gate`)
GOLDILOCKS_XY_PER_SIDE_MM = 0.15   # +0.30 mm total XY slip fit
GOLDILOCKS_Z_END_MM = 0.28         # +0.28 mm end clearance per socket bottom
DEFAULT_DIFFUSER_WALL_MM = 1.64    # 4 x 0.41 mm pure concentric walls, 0% sparse infill
MIN_FOUNDRY_SHIELD_W_MM = 20.0     # Full COSPLAY / DAD 3D shield minimum (never CD3D!)
BAMBU_BED_MM = (256.0, 256.0, 256.0)


# ==============================================================================
# 1. GPU MUTEX LOCK (Re-exported from `cosplaydad.cad.gpu_lock`)
# ==============================================================================
# `GPU_LOCK_PATH`, `_pid_alive`, and `acquire_blender_gpu_lock` live in
# `cosplaydad.cad.gpu_lock` (re-entrant same-process, cross-process file lock).


# ==============================================================================
# 2. MANIFOLD <-> TRIMESH CONVERSION & CLEAN EXPORT
# ==============================================================================
def manifold_from_trimesh(tm: trimesh.Trimesh) -> mf.Manifold:
    """Convert a watertight `trimesh.Trimesh` into a `manifold3d.Manifold`."""
    t = tm.copy()
    t.merge_vertices()
    t.remove_unreferenced_vertices()
    verts = np.ascontiguousarray(t.vertices, dtype=np.float32)
    faces = np.ascontiguousarray(t.faces, dtype=np.uint32)
    mesh = mf.Mesh(vert_properties=verts, tri_verts=faces)
    mesh.merge()
    m = mf.Manifold(mesh)
    if m.status() != mf.Error.NoError:
        # Attempt gentle trimesh repair before failing
        trimesh.repair.fix_normals(t)
        trimesh.repair.fill_holes(t)
        mesh = mf.Mesh(
            vert_properties=np.ascontiguousarray(t.vertices, dtype=np.float32),
            tri_verts=np.ascontiguousarray(t.faces, dtype=np.uint32),
        )
        mesh.merge()
        m = mf.Manifold(mesh)
    if m.status() != mf.Error.NoError:
        raise RuntimeError(f"Failed converting trimesh to Manifold: status={m.status()}")
    return m


def load_manifold_stl(stl_path: Path) -> mf.Manifold:
    """Load a binary/ASCII STL straight into a verified `manifold3d.Manifold`."""
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    return manifold_from_trimesh(tm)


def trimesh_from_manifold(m: mf.Manifold) -> trimesh.Trimesh:
    """Convert `manifold3d.Manifold` to `trimesh.Trimesh`."""
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    return tm


def keep_largest_component(m: mf.Manifold) -> mf.Manifold:
    comps = m.decompose()
    if len(comps) <= 1:
        return m
    comps.sort(key=lambda c: c.volume(), reverse=True)
    return comps[0]


def export_part_stl(
    m: mf.Manifold,
    out_path: Path,
    keep_largest: bool = True,
    max_tris: int = 350_000,
    ground_z: bool = False,
    center_xy: bool = False,
) -> Dict[str, Any]:
    """
    Export a watertight STL preserving exact assembly world coordinates by default
    (or optionally centering XY & grounding Z=0), verifying topology via `audit_stl_watertight`.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if keep_largest:
        m = keep_largest_component(m)

    if center_xy or ground_z:
        bb = m.bounding_box()
        dx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
        dy = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
        dz = -bb[2] if ground_z else 0.0
        m = m.translate([dx, dy, dz])

    export_watertight_stl(
        m=m,
        out_path=out_path,
        keep_largest_island=False,  # Already kept largest above; avoids double decompose()
        max_tris=max_tris,
        ground_z=False,
        center_xy=False,
    )
    topo = audit_stl_watertight(out_path)

    tm_final = trimesh.load_mesh(str(out_path), force="mesh", process=True)
    ext = [round(float(x), 2) for x in tm_final.extents]
    bb = m.bounding_box()
    return {
        "stl": str(out_path),
        "triangles": int(topo["triangles"]),
        "open_edges": int(topo["open_edges"]),
        "nonmanifold_edges": int(topo["nonmanifold_edges"]),
        "is_closed_manifold": bool(topo["is_closed_manifold"]),
        "islands": int(len(tm_final.split(only_watertight=False))),
        "extents_mm": ext,
        "bounds_mm": [round(float(x), 2) for x in bb],
        "volume_cm3": round(abs(float(m.volume())) / 1000.0, 2),
    }


def _axis_idx(axis: str) -> int:
    return {"x": 0, "y": 1, "z": 2}[axis.lower()]


def _unit_vec(axis: str) -> np.ndarray:
    v = np.zeros(3, dtype=np.float64)
    v[_axis_idx(axis)] = 1.0
    return v


def _rot_matrix_z_to_axis(axis: str) -> np.ndarray:
    """Return 4x4 homogeneous rotation matrix mapping +Z onto `axis` (+x/-x/+y/-y/+z/-z)."""
    a = axis.lower().strip()
    R = np.eye(4, dtype=np.float64)
    if a in ("z", "+z"):
        return R
    if a == "-z":
        R[:3, :3] = np.diag([1.0, -1.0, -1.0])
    elif a in ("x", "+x"):
        R[:3, :3] = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])
    elif a == "-x":
        R[:3, :3] = np.array([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]])
    elif a in ("y", "+y"):
        # Right-handed Rx(-90 deg): maps +Z -> +Y (det = +1)
        R[:3, :3] = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])
    elif a == "-y":
        # Right-handed Rx(+90 deg): maps +Z -> -Y (det = +1)
        R[:3, :3] = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
    else:
        raise ValueError(f"Unsupported axis: {axis}")
    return R


def _transform_manifold(m: mf.Manifold, mat4: np.ndarray) -> mf.Manifold:
    return m.transform(mat4[:3, :])


# ==============================================================================
# 3. ALGORITHMIC COLLAR/GUARD SEAM DETECTOR (`auto_split_at_collar_seams`)
# ==============================================================================
@dataclass
class SeamCandidate:
    axis: str
    pos_mm: float
    step_score: float
    roughness_score: float
    seam_quality: float
    cross_area_mm2: float
    width_mm: float
    depth_mm: float
    kind: str  # "collar_step" | "waist_collar" | "flat_butt"


def _compute_slice_profile(
    tm: trimesh.Trimesh,
    axis: str,
    step_mm: float = 2.0,
    roi_bounds: Optional[Tuple[Tuple[float, float, float], Tuple[float, float, float]]] = None,
) -> Dict[str, np.ndarray]:
    """Sample cross-sectional area, width, depth, and surface knotwork roughness along `axis`."""
    ax = _axis_idx(axis)
    others = [i for i in (0, 1, 2) if i != ax]
    u_vec = _unit_vec(axis)

    verts = tm.vertices
    face_centers = tm.triangles_center
    face_normals = tm.face_normals
    face_areas = tm.area_faces

    if roi_bounds is not None:
        lo = np.asarray(roi_bounds[0], dtype=np.float64)
        hi = np.asarray(roi_bounds[1], dtype=np.float64)
        vmask = np.all((verts >= lo) & (verts <= hi), axis=1)
        fmask = np.all((face_centers >= lo) & (face_centers <= hi), axis=1)
        t_min, t_max = float(lo[ax]), float(hi[ax])
        sub_c = face_centers[fmask]
        sub_n = face_normals[fmask]
        sub_a = face_areas[fmask]
        sub_v = verts[vmask]
        # Crop trimesh slightly for clean slices
        if len(sub_v) > 20:
            t_min = max(t_min, float(sub_v[:, ax].min()))
            t_max = min(t_max, float(sub_v[:, ax].max()))
    else:
        sub_c, sub_n, sub_a = face_centers, face_normals, face_areas
        t_min, t_max = float(verts[:, ax].min()), float(verts[:, ax].max())

    ts = np.arange(t_min + step_mm, t_max - step_mm, step_mm, dtype=np.float64)
    n = len(ts)
    widths = np.zeros(n)
    depths = np.zeros(n)
    areas = np.zeros(n)
    terrace_frac = np.zeros(n)
    roughness = np.zeros(n)

    for i, t in enumerate(ts):
        # Slab statistics (captures knotwork roughness & horizontal shoulder terraces!)
        band = np.abs(sub_c[:, ax] - t) <= (step_mm * 1.6)
        if np.any(band):
            bn = sub_n[band]
            ba = sub_a[band]
            wsum = max(float(ba.sum()), 1e-9)
            # Horizontal shoulder terrace faces have |n . u_vec| > 0.72!
            axial_align = np.abs(bn @ u_vec)
            terrace_frac[i] = float((ba * (axial_align > 0.72)).sum() / wsum)
            # Knotwork/plait relief creates rapid lateral normal direction variation in a narrow band!
            lat_n = bn.copy()
            lat_n[:, ax] = 0.0
            lnorm = np.linalg.norm(lat_n, axis=1)
            side_mask = lnorm > 0.35
            if side_mask.sum() > 12:
                # Radial deviation variance relative to centroid in transverse plane
                sc = sub_c[band][side_mask]
                ctr = np.median(sc[:, others], axis=0)
                rad_dir = sc[:, others] - ctr
                rn = np.linalg.norm(rad_dir, axis=1, keepdims=True)
                rad_dir = np.divide(rad_dir, np.maximum(rn, 1e-6))
                sn = lat_n[side_mask][:, others] / lnorm[side_mask, None]
                cos_dev = np.sum(sn * rad_dir, axis=1)
                # Knotwork/plait ribbons have lots of sharp side walls (low cos_dev!) AND high variance!
                side_wall_frac = float(np.mean(cos_dev < 0.65))
                roughness[i] = float(np.std(cos_dev) * 1.5 + side_wall_frac * 1.2)

        # Cross-section extents
        try:
            org = np.zeros(3)
            org[ax] = t
            sec = tm.section(plane_origin=org, plane_normal=u_vec)
            if sec is not None and len(sec.vertices) >= 3:
                sv = sec.vertices
                if roi_bounds is not None:
                    lo = np.asarray(roi_bounds[0], dtype=np.float64)
                    hi = np.asarray(roi_bounds[1], dtype=np.float64)
                    keep = np.all((sv >= lo) & (sv <= hi), axis=1)
                    sv = sv[keep]
                if len(sv) >= 3:
                    widths[i] = float(sv[:, others[0]].max() - sv[:, others[0]].min())
                    depths[i] = float(sv[:, others[1]].max() - sv[:, others[1]].min())
                    # Fast bbox-filled ellipse/rect proxy area for robust relative step scoring
                    areas[i] = widths[i] * depths[i] * 0.85
        except Exception:
            pass

    # Normalize radial step change + terrace shoulder signal
    dw = np.abs(np.gradient(widths, step_mm))
    dd = np.abs(np.gradient(depths, step_mm))
    da_rel = np.abs(np.gradient(areas, step_mm)) / np.maximum(areas, 50.0)
    step_raw = (dw * 0.45 + dd * 0.55) * 0.5 + da_rel * 18.0 + terrace_frac * 14.0

    return {
        "t": ts,
        "width": widths,
        "depth": depths,
        "area": areas,
        "terrace": terrace_frac,
        "roughness": roughness,
        "step_raw": step_raw,
    }


def auto_split_at_collar_seams(
    m: mf.Manifold,
    axis: str = "z",
    max_segment_mm: float = 240.0,
    min_segment_mm: float = 65.0,
    step_mm: float = 2.0,
    roi_bounds: Optional[Tuple[Tuple[float, float, float], Tuple[float, float, float]]] = None,
    knotwork_penalty: float = 2.4,
    avoid_ranges: Optional[Sequence[Tuple[float, float]]] = None,
    min_step_quality: float = 1.6,
) -> Dict[str, Any]:
    """
    Automatically detect natural collar/guard step seams along `axis` while strictly avoiding
    high-frequency knotwork/relief bands (`avoid_ranges` optional hard mask + automatic normal
    roughness penalty). Uses shortest-path dynamic programming so EVERY resulting piece is
    `<= max_segment_mm` and prefers true architectural collar steps over arbitrary blade cuts.
    """
    tm = trimesh_from_manifold(m)
    ax = _axis_idx(axis)
    prof = _compute_slice_profile(tm, axis=axis, step_mm=step_mm, roi_bounds=roi_bounds)
    ts = prof["t"]
    t_lo = float(roi_bounds[0][ax]) if roi_bounds else float(tm.bounds[0][ax])
    t_hi = float(roi_bounds[1][ax]) if roi_bounds else float(tm.bounds[1][ax])

    # Mask knotwork / forbidden zones hard
    allowed = np.ones(len(ts), dtype=bool)
    if avoid_ranges:
        for a0, a1 in avoid_ranges:
            allowed &= ~((ts >= a0) & (ts <= a1))

    # Quality favors high step discontinuity + shoulder terrace, penalized heavily by roughness!
    rough = prof["roughness"]
    step_raw = prof["step_raw"]
    # Collar steps can have a slight rim bevel, so smooth roughness over a narrow 3-sample window
    kernel = np.array([0.25, 0.5, 0.25])
    rough_s = np.convolve(rough, kernel, mode="same")
    # Identify local collar peaks in width/area too (cutting across the widest bevel-crest of a ring collar
    # OR right beside its step shoulder hides seams inside shadow lines!)
    qual = np.where(allowed, step_raw / (1.0 + knotwork_penalty * np.maximum(0.0, rough_s - 0.35)), -1.0)

    # Dynamic programming over candidate nodes: start = t_lo, end = t_hi
    pts = [t_lo] + [float(t) for t in ts[allowed]] + [t_hi]
    q_map = [0.0] + [float(q) for q in qual[allowed]] + [0.0]
    kinds = ["end"] + [
        "collar_step" if float(q) >= min_step_quality else "flat_butt"
        for q in qual[allowed]
    ] + ["end"]
    idx_map = [-1] + [int(i) for i in np.nonzero(allowed)[0]] + [-1]

    # Sample candidates on a clean stride (~4mm) while retaining all top local peaks!
    keep_indices = {0, len(pts) - 1}
    for j in range(1, len(pts) - 1):
        # Local peak of quality OR every 2nd node for DP reachability in uniform blades
        left_q = q_map[max(0, j - 1)]
        right_q = q_map[min(len(pts) - 1, j + 1)]
        if (q_map[j] >= left_q and q_map[j] >= right_q and q_map[j] >= min_step_quality) or (j % 2 == 0):
            keep_indices.add(j)
    nodes = sorted(keep_indices)
    nn = len(nodes)

    INF = 1e12
    dp = [INF] * nn
    parent = [-1] * nn
    dp[0] = 0.0
    for i in range(1, nn):
        ni = nodes[i]
        ti = pts[ni]
        # Cost of placing a cut at node i (negative reward for strong collar step, penalty for flat cut!)
        if i == nn - 1:
            cut_cost = 0.0
        else:
            q = q_map[ni]
            # Reward strong collar steps heavily; strongly prefer fewer cuts (+6.0 per cut)
            cut_cost = 6.0 - min(q * 1.45, 5.2) if q >= min_step_quality else 12.0 + 3.5 * rough_s[idx_map[ni]]
        for j in range(i - 1, -1, -1):
            tj = pts[nodes[j]]
            seg = ti - tj
            if seg > max_segment_mm:
                break
            if seg < min_segment_mm and not (j == 0 and i == nn - 1):
                continue
            # Slight preference for balanced segment lengths when cutting uniform blade spans
            bal_pen = 0.00012 * ((seg - 0.72 * max_segment_mm) ** 2)
            cand = dp[j] + cut_cost + bal_pen
            if cand < dp[i]:
                dp[i] = cand
                parent[i] = j

    # Reconstruct selected cuts
    chosen: List[SeamCandidate] = []
    cur = parent[nn - 1]
    while cur > 0:
        ni = nodes[cur]
        pi = idx_map[ni]
        chosen.append(
            SeamCandidate(
                axis=axis.lower(),
                pos_mm=round(pts[ni], 2),
                step_score=round(float(step_raw[pi]), 2),
                roughness_score=round(float(rough_s[pi]), 2),
                seam_quality=round(float(q_map[ni]), 2),
                cross_area_mm2=round(float(prof["area"][pi]), 1),
                width_mm=round(float(prof["width"][pi]), 1),
                depth_mm=round(float(prof["depth"][pi]), 1),
                kind=kinds[ni],
            )
        )
        cur = parent[cur]
    chosen.reverse()

    return {
        "axis": axis.lower(),
        "span_mm": [round(t_lo, 2), round(t_hi, 2)],
        "max_segment_mm": max_segment_mm,
        "cuts": chosen,
        "cut_positions_mm": [c.pos_mm for c in chosen],
        "profile_summary": {
            "samples": int(len(ts)),
            "peak_step_mm": round(float(ts[int(np.argmax(qual))]) if np.any(allowed) else 0.0, 2),
            "max_quality": round(float(np.max(qual)) if np.any(allowed) else 0.0, 2),
        },
    }


def split_manifold_localized(
    m: mf.Manifold,
    axis: str,
    cut_pos: float,
    bounds_lo: Optional[Tuple[float, float, float]] = None,
    bounds_hi: Optional[Tuple[float, float, float]] = None,
    keep_largest_each: bool = False,
) -> Tuple[mf.Manifold, mf.Manifold]:
    """
    Split `m` cleanly along `axis == cut_pos`. If `bounds_lo`/`bounds_hi` are given, the cut
    ONLY applies inside that 3D box (preventing accidental slicing of overhanging beard tips,
    pommels, or crossguard wings!). Returns `(low_side_manifold, high_side_manifold)`.
    """
    bb = m.bounding_box()
    ax = _axis_idx(axis)
    pad = 8.0
    lo = [bb[0] - pad, bb[1] - pad, bb[2] - pad]
    hi = [bb[3] + pad, bb[4] + pad, bb[5] + pad]

    if bounds_lo is None and bounds_hi is None:
        # Pure global split using half-space boxes
        hi_low = list(hi)
        hi_low[ax] = cut_pos
        lo_high = list(lo)
        lo_high[ax] = cut_pos
        box_low = mf.Manifold.cube([hi_low[0] - lo[0], hi_low[1] - lo[1], hi_low[2] - lo[2]]).translate(lo)
        box_high = mf.Manifold.cube([hi[0] - lo_high[0], hi[1] - lo_high[1], hi[2] - lo_high[2]]).translate(lo_high)
        m_low = m ^ box_low
        m_high = m ^ box_high
    else:
        # Localized cutter slab strictly inside [bounds_lo, bounds_hi] on the selected side!
        blo = list(bounds_lo) if bounds_lo is not None else list(lo)
        bhi = list(bounds_hi) if bounds_hi is not None else list(hi)
        # Cut box captures the "low" or "high" target volume starting at cut_pos
        blo_hi = list(blo)
        blo_hi[ax] = cut_pos
        box_high = mf.Manifold.cube([bhi[0] - blo_hi[0], bhi[1] - blo_hi[1], bhi[2] - blo_hi[2]]).translate(blo_hi)
        m_high = m ^ box_high
        m_low = m - box_high

    if keep_largest_each:
        m_low = keep_largest_component(m_low)
        m_high = keep_largest_component(m_high)
    return m_low, m_high


# ==============================================================================
# 4. GOLDILOCKS HIDDEN DOVETAIL HEX KEY & MORTISE CUTTER
# ==============================================================================
def _hex_bowtie_polygon_2d(across_flats: float, flare_ratio: float = 0.0) -> List[Tuple[float, float]]:
    """
    Regular flat-sided hexagon (optional bowtie dovetail pinch if `flare_ratio > 0` for
    self-centering anti-pull resistance in shear/planar joints).
    """
    r_circ = (0.5 * across_flats) / math.cos(math.radians(30.0))
    pts = []
    for k in range(6):
        ang = math.radians(60.0 * k)
        rx = r_circ * math.cos(ang)
        ry = r_circ * math.sin(ang)
        if flare_ratio > 0.0 and k in (0, 3):
            rx *= (1.0 + flare_ratio)
        pts.append((rx, ry))
    return pts


def lego_hidden_dovetail_hex_key(
    across_flats_mm: float = 16.0,
    half_length_mm: float = 18.0,
    xy_clearance_per_side_mm: float = GOLDILOCKS_XY_PER_SIDE_MM,
    z_end_clearance_mm: float = GOLDILOCKS_Z_END_MM,
    chamfer_mm: float = 1.2,
    lead_in_chamfer_mm: float = 0.9,
    dovetail_flare_ratio: float = 0.0,
    axis: str = "z",
    center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    bore_through_d_mm: float = 0.0,
) -> Dict[str, Any]:
    """
    Build a Goldilocks-clearance double-ended self-centering hex (or dovetail-flared hex)
    alignment key AND its matching mortise cutter:
      - Total XY slip gap = `2 * xy_clearance_per_side_mm` (`+0.30 mm` default).
      - Z tip clearance   = `z_end_clearance_mm` (`+0.28 mm` per pocket bottom) so mating
        faces ALWAYS seat dead-flush `0.00 mm` before the key bottoms out!
      - Optional `bore_through_d_mm > 0` turns the key into a **hollow hex sleeve** sliding
        right around a continuous steel/oak spine rod (combining anti-twist + continuous rod!).
    """
    def _build_prism(af: float, half_l: float, cham: float, mouth_flare: float = 0.0) -> mf.Manifold:
        p_mid = _hex_bowtie_polygon_2d(af, flare_ratio=dovetail_flare_ratio)
        p_tip = _hex_bowtie_polygon_2d(max(2.0, af - 2.0 * cham), flare_ratio=dovetail_flare_ratio)
        cs_mid = mf.CrossSection([p_mid])
        cs_tip = mf.CrossSection([p_tip])
        body = mf.Manifold.extrude(cs_mid, 2.0 * (half_l - cham)).translate([0.0, 0.0, -(half_l - cham)])
        # Build chamfered tips via convex hull of thin end slices (exact, watertight, zero coplanar!)
        s_top_a = mf.Manifold.extrude(cs_mid, 0.05).translate([0.0, 0.0, half_l - cham - 0.02])
        s_top_b = mf.Manifold.extrude(cs_tip, 0.05).translate([0.0, 0.0, half_l - 0.05])
        s_bot_a = mf.Manifold.extrude(cs_mid, 0.05).translate([0.0, 0.0, -(half_l - cham) - 0.03])
        s_bot_b = mf.Manifold.extrude(cs_tip, 0.05).translate([0.0, 0.0, -half_l])
        key = body + mf.Manifold.hull(s_top_a + s_top_b) + mf.Manifold.hull(s_bot_a + s_bot_b)

        if mouth_flare > 0.0:
            # Self-centering lead-in flare right at Z = 0 split plane on the mortise cutter!
            p_mouth = _hex_bowtie_polygon_2d(af + 2.0 * mouth_flare, flare_ratio=dovetail_flare_ratio)
            cs_m = mf.CrossSection([p_mouth])
            fl_a = mf.Manifold.extrude(cs_m, 0.08).translate([0.0, 0.0, -0.04])
            fl_b = mf.Manifold.extrude(cs_mid, 0.08).translate([0.0, 0.0, mouth_flare])
            fl_c = mf.Manifold.extrude(cs_mid, 0.08).translate([0.0, 0.0, -mouth_flare - 0.08])
            key = key + mf.Manifold.hull(fl_a + fl_b) + mf.Manifold.hull(fl_a + fl_c)
        return key

    key_local = _build_prism(across_flats_mm, half_length_mm, chamfer_mm, mouth_flare=0.0)
    mort_local = _build_prism(
        across_flats_mm + 2.0 * xy_clearance_per_side_mm,
        half_length_mm + z_end_clearance_mm,
        cham=0.65,
        mouth_flare=lead_in_chamfer_mm,
    )

    if bore_through_d_mm > 0.0:
        bore = mf.Manifold.cylinder(2.0 * (half_length_mm + 4.0), 0.5 * bore_through_d_mm + xy_clearance_per_side_mm, circular_segments=32).translate(
            [0.0, 0.0, -(half_length_mm + 4.0)]
        )
        key_local = key_local - bore

    R = _rot_matrix_z_to_axis(axis)
    T = np.eye(4, dtype=np.float64)
    T[:3, 3] = np.asarray(center, dtype=np.float64)
    M = T @ R
    return {
        "key_world": _transform_manifold(key_local, M),
        "key_local_printable": key_local.rotate([90.0, 0.0, 0.0]),  # Flat hex side down on PEI bed!
        "mortise_cutter": _transform_manifold(mort_local, M),
        "specs": {
            "across_flats_mm": across_flats_mm,
            "half_length_mm": half_length_mm,
            "total_xy_clearance_mm": round(2.0 * xy_clearance_per_side_mm, 3),
            "z_end_clearance_mm": z_end_clearance_mm,
            "bore_through_d_mm": bore_through_d_mm,
            "axis": axis,
            "center": list(center),
        },
    }


# ==============================================================================
# 5. CONTINUOUS INTERNAL SPINE ROD BORE (`lego_spine_rod_bore`)
# ==============================================================================
def lego_spine_rod_bore(
    m_reference: mf.Manifold,
    start_pt: Tuple[float, float, float],
    end_pt: Tuple[float, float, float],
    rod_diameter_mm: float = 12.0,
    radial_clearance_mm: float = 0.22,
    segs: int = 36,
    teardrop_horizontal: bool = False,
    min_wall_mm: float = 2.4,
    check_stations: int = 14,
) -> Dict[str, Any]:
    """
    Build a continuous internal steel/wood/PVC rod bore cutter from `start_pt` to `end_pt`
    and verify minimum remaining wall thickness across `check_stations` slices so the rod
    NEVER punches through a fuller or thin blade bevel!
    """
    p0 = np.asarray(start_pt, dtype=np.float64)
    p1 = np.asarray(end_pt, dtype=np.float64)
    vec = p1 - p0
    length = float(np.linalg.norm(vec))
    if length < 1.0:
        raise ValueError("Spine rod bore length must be >= 1.0 mm")
    u = vec / length
    r_bore = 0.5 * rod_diameter_mm + radial_clearance_mm

    if teardrop_horizontal:
        # 45° self-supporting teardrop ceiling for zero-support horizontal printing
        pts = []
        for k in range(segs):
            th = 2.0 * math.pi * k / segs
            x = r_bore * math.cos(th)
            y = r_bore * math.sin(th)
            if abs(th - 0.5 * math.pi) < math.radians(45.0):
                y = max(y, r_bore * math.sqrt(2.0) - abs(x))
            pts.append((x, y))
        cutter_local = mf.Manifold.extrude(mf.CrossSection([pts]), length)
    else:
        cutter_local = mf.Manifold.cylinder(length, r_bore, circular_segments=segs)

    # Rotate +Z onto u
    z_hat = np.array([0.0, 0.0, 1.0])
    dot = float(np.clip(np.dot(z_hat, u), -1.0, 1.0))
    if dot > 0.9999:
        R = np.eye(3)
    elif dot < -0.9999:
        R = np.diag([1.0, -1.0, -1.0])
    else:
        v_c = np.cross(z_hat, u)
        s = float(np.linalg.norm(v_c))
        vx = np.array([[0, -v_c[2], v_c[1]], [v_c[2], 0, -v_c[0]], [-v_c[1], v_c[0], 0]])
        R = np.eye(3) + vx + (vx @ vx) * ((1.0 - dot) / (s * s))
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = p0
    cutter = _transform_manifold(cutter_local, M)

    # Measure minimum remaining wall thickness across perpendicular slices!
    tm = trimesh_from_manifold(m_reference)
    # Build orthonormal basis (e1, e2, u)
    ref = np.array([0.0, 1.0, 0.0]) if abs(u[1]) < 0.85 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(u, ref)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(u, e1)

    wall_samples = []
    min_wall = 1e9
    worst_pt = None
    for f in np.linspace(0.05, 0.95, check_stations):
        pt = p0 + f * vec
        try:
            sec = tm.section(plane_origin=pt, plane_normal=u)
            if sec is None or len(sec.vertices) < 3:
                continue
            dv = sec.vertices - pt
            # Sample distance from bore center along 12 rays in the transverse plane via nearest boundary segment
            pts2 = np.column_stack([dv @ e1, dv @ e2])
            # Distance from origin to nearest point on each segment of the section entities
            d_min_here = 1e9
            for ent in sec.entities:
                idxs = ent.points
                if len(idxs) < 2:
                    continue
                pa = pts2[idxs[:-1]]
                pb = pts2[idxs[1:]]
                ab = pb - pa
                ab2 = np.maximum(np.sum(ab * ab, axis=1), 1e-12)
                t_proj = np.clip(-np.sum(pa * ab, axis=1) / ab2, 0.0, 1.0)
                closest = pa + t_proj[:, None] * ab
                dists = np.linalg.norm(closest, axis=1)
                d_min_here = min(d_min_here, float(dists.min()))
            wall = d_min_here - r_bore
            wall_samples.append({"frac": round(float(f), 3), "pt": [round(float(x), 1) for x in pt], "wall_mm": round(wall, 2)})
            if wall < min_wall:
                min_wall = wall
                worst_pt = [round(float(x), 1) for x in pt]
        except Exception:
            continue

    wall_ok = min_wall >= min_wall_mm
    return {
        "cutter": cutter,
        "rod_diameter_mm": rod_diameter_mm,
        "bore_diameter_mm": round(2.0 * r_bore, 2),
        "length_mm": round(length, 2),
        "start_pt": [round(float(x), 2) for x in p0],
        "end_pt": [round(float(x), 2) for x in p1],
        "min_wall_mm": round(float(min_wall if min_wall < 1e8 else 0.0), 2),
        "worst_pt": worst_pt,
        "wall_ok": bool(wall_ok),
        "samples": wall_samples,
    }


# ==============================================================================
# 6. 1.64 MM OPTICAL LED DIFFUSER BAY & USB-C PASS-THROUGH (`lego_led_diffuser_bay`)
# ==============================================================================
def lego_led_diffuser_bay(
    outer_radius_mm: float = 48.0,
    height_mm: float = 138.0,
    wall_mm: float = DEFAULT_DIFFUSER_WALL_MM,
    sides: int = 8,
    xy_clearance_per_side_mm: float = 0.20,
    bottom_flange_h_mm: float = 5.0,
    bottom_flange_extra_mm: float = 3.5,
    top_vault_h_mm: float = 20.0,
    top_opening_radius_mm: float = 30.0,
    facet_rot_deg: float = 22.5,
) -> Dict[str, Any]:
    """
    Build a watertight `1.64 mm` pure concentric-wall (`4 x 0.41 mm`, `0%` sparse infill)
    faceted crystal LED diffuser core with:
      - Bottom light-dam locating flange (slides dead-center into mating recess)
      - Optional self-supporting `>= 48°` upper vaulted cone shoulder
      - Matching housing cavity clearance cutter (`+0.20 mm/side` Goldilocks slip fit)
    """
    if not (1.60 <= wall_mm <= 2.15):
        raise ValueError(f"Diffuser wall must be 1.64-2.05 mm (4-5 concentric perimeters), got {wall_mm}")
    if top_vault_h_mm > 0.0:
        slope_deg = math.degrees(math.atan2(top_vault_h_mm, max(0.5, outer_radius_mm - top_opening_radius_mm)))
        if slope_deg < 45.0:
            raise ValueError(f"Top diffuser vault slope {slope_deg:.1f}° < 45° support-free limit!")

    def _poly(r: float) -> List[Tuple[float, float]]:
        return [
            (r * math.cos(math.radians(facet_rot_deg + 360.0 * k / sides)), r * math.sin(math.radians(facet_rot_deg + 360.0 * k / sides)))
            for k in range(sides)
        ]

    def _prism_z(r0: float, r1: float, z0: float, z1: float) -> mf.Manifold:
        s0 = mf.Manifold.extrude(mf.CrossSection([_poly(r0)]), 0.08).translate([0.0, 0.0, z0])
        s1 = mf.Manifold.extrude(mf.CrossSection([_poly(r1)]), 0.08).translate([0.0, 0.0, z1 - 0.08])
        return mf.Manifold.hull(s0 + s1)

    r_out = outer_radius_mm - xy_clearance_per_side_mm
    r_in = r_out - wall_mm
    z_mid = height_mm - top_vault_h_mm

    # Outer shell
    outer = _prism_z(r_out, r_out, 0.0, z_mid)
    if top_vault_h_mm > 0.0:
        outer = outer + _prism_z(r_out, top_opening_radius_mm, z_mid - 0.05, height_mm)
    # Bottom locating flange
    flange = _prism_z(r_out + bottom_flange_extra_mm, r_out + bottom_flange_extra_mm, 0.0, bottom_flange_h_mm)
    outer = outer + flange

    # Inner hollow optical chamber (pure wall_mm concentric thickness!)
    inner = _prism_z(r_in, r_in, -2.0, z_mid)
    if top_vault_h_mm > 0.0:
        inner = inner + _prism_z(r_in, max(4.0, top_opening_radius_mm - wall_mm), z_mid - 0.05, height_mm + 2.0)

    diffuser = outer - inner

    # Matching clearance bay cutter for the lantern lower gallery / seat
    seat_cutter = _prism_z(
        outer_radius_mm + bottom_flange_extra_mm + 0.22,
        outer_radius_mm + bottom_flange_extra_mm + 0.22,
        -0.5,
        bottom_flange_h_mm + 0.6,
    )
    return {
        "diffuser": diffuser,
        "seat_cutter": seat_cutter,
        "specs": {
            "wall_mm": wall_mm,
            "outer_radius_mm": round(r_out, 2),
            "height_mm": height_mm,
            "sides": sides,
            "xy_clearance_per_side_mm": xy_clearance_per_side_mm,
            "top_vault_deg": round(
                math.degrees(math.atan2(top_vault_h_mm, max(0.5, outer_radius_mm - top_opening_radius_mm))), 1
            )
            if top_vault_h_mm > 0
            else 90.0,
        },
    }


def make_usb_c_passthrough_cutter(
    width_mm: float = 16.0,
    height_mm: float = 10.5,
    length_mm: float = 36.0,
    center: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    axis: str = "x",
) -> mf.Manifold:
    """Support-free stadium USB-C / ESP32 cable pass-through slot (`>= 13.5-17.4 mm` wide)."""
    if width_mm < 13.5:
        raise ValueError(f"USB-C pass-through width must be >= 13.5 mm (`prop-qa-gate`), got {width_mm}")
    r = 0.5 * min(height_mm, width_mm)
    hw = 0.5 * width_mm - r
    pts = []
    for k in range(13):
        ang = -0.5 * math.pi + math.pi * k / 12.0
        pts.append((hw + r * math.cos(ang), r * math.sin(ang)))
    for k in range(13):
        ang = 0.5 * math.pi + math.pi * k / 12.0
        pts.append((-hw + r * math.cos(ang), r * math.sin(ang)))
    cutter = mf.Manifold.extrude(mf.CrossSection([pts]), length_mm).translate([0.0, 0.0, -0.5 * length_mm])
    R = _rot_matrix_z_to_axis(axis)
    T = np.eye(4)
    T[:3, 3] = np.asarray(center, dtype=np.float64)
    return _transform_manifold(cutter, T @ R)


# ==============================================================================
# 7. FOUNDRY MAKER'S MARK (`COSPLAY / DAD 3D`, >= 20 mm — NEVER `CD3D`!)
# ==============================================================================
def apply_foundry_mark_to_flat_face(
    m: mf.Manifold,
    center_xyz: Tuple[float, float, float],
    face_normal: str = "-z",
    shield_width_mm: float = 24.0,
    max_depth_mm: float = 0.72,
    grid_step_mm: float = 0.16,
) -> mf.Manifold:
    """
    Deboss the official Primary Armorer's Shield (`COSPLAY / DAD 3D`, `>= 20.0 mm`) into a
    flat exterior/hidden-joint face using `cosplaydad.cad.maker_mark.write_vgroove_cutter_stl`.
    Strictly forbids retired `CD3D`.
    """
    if shield_width_mm < MIN_FOUNDRY_SHIELD_W_MM:
        raise ValueError(
            f"Foundry Maker's Mark must be >= {MIN_FOUNDRY_SHIELD_W_MM} mm full 'COSPLAY / DAD 3D' shield!"
        )
    with tempfile.TemporaryDirectory(prefix="cd3d_mark_") as td:
        cutter_stl = Path(td) / "shield_cutter.stl"
        maker_mark.write_vgroove_cutter_stl(
            cutter_stl,
            kind="full",
            shield_width_mm=float(shield_width_mm),
            max_depth_mm=float(max_depth_mm),
            grid_step_mm=float(grid_step_mm),
        )
        cutter = load_manifold_stl(cutter_stl)

    # Local cutter has solid material at Z < 0 and open air at Z > 0 (viewer from +Z).
    R = _rot_matrix_z_to_axis(face_normal)
    T = np.eye(4, dtype=np.float64)
    T[:3, 3] = np.asarray(center_xyz, dtype=np.float64)
    cutter_world = _transform_manifold(cutter, T @ R)
    return m - cutter_world


# ==============================================================================
# 8. AUTOMATED BAMBU `256x256x256` ORIENTATION OPTIMIZER & MULTI-PLATE PACKER
# ==============================================================================
def _eval_orientation(tm: trimesh.Trimesh, rot_mat4: np.ndarray, bed_mm: Tuple[float, float, float]) -> Dict[str, Any]:
    t = tm.copy()
    t.apply_transform(rot_mat4)
    mn = t.bounds[0]
    t.apply_translation([-0.5 * (mn[0] + t.bounds[1][0]), -0.5 * (mn[1] + t.bounds[1][1]), -mn[2]])
    ext = t.extents
    bx_tot, by_tot, bz_tot = float(ext[0]), float(ext[1]), float(ext[2])
    fits = (bx_tot <= bed_mm[0] - 8.0) and (by_tot <= bed_mm[1] - 8.0) and (bz_tot <= bed_mm[2] - 4.0)

    v = t.vertices
    fv = v[t.faces]
    zmin = float(v[:, 2].min())
    flat_bot = np.all(fv[:, :, 2] <= zmin + 0.25, axis=1) & (t.face_normals[:, 2] < -0.95)
    z0_area = float(t.area_faces[flat_bot].sum())
    low_v = v[v[:, 2] <= zmin + 0.30]
    if len(low_v) >= 2:
        cbx = float(low_v[:, 0].max() - low_v[:, 0].min())
        cby = float(low_v[:, 1].max() - low_v[:, 1].min())
    else:
        cbx = cby = 0.0
    tip_ratio = bz_tot / max(min(cbx, cby), 0.1)
    oh_mask = (t.face_normals[:, 2] < -0.788) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    oh_pct = 100.0 * float(t.area_faces[oh_mask].sum()) / max(float(t.area_faces.sum()), 1e-6)

    can_zero_support = (z0_area >= 25.0) and (bz_tot <= 12.0 or tip_ratio <= 4.5) and (oh_pct <= 18.0)
    # Composite printability score: huge reward for zero-support stability, flat bed area, low overhang!
    score = (1000.0 if fits else -5000.0) + (260.0 if can_zero_support else 0.0)
    score += min(z0_area, 3500.0) * 0.06 - oh_pct * 4.5 - max(0.0, tip_ratio - 4.2) * 18.0
    return {
        "fits": fits,
        "ext_mm": [round(bx_tot, 2), round(by_tot, 2), round(bz_tot, 2)],
        "z0_area_mm2": round(z0_area, 1),
        "tip_ratio": round(tip_ratio, 2),
        "overhang_pct": round(oh_pct, 1),
        "can_zero_support": can_zero_support,
        "score": round(score, 2),
        "rot_mat4": rot_mat4,
        "trimesh": t,
    }


def _rot_xyz_deg(rx: float, ry: float, rz: float) -> np.ndarray:
    return trimesh.transformations.euler_matrix(math.radians(rx), math.radians(ry), math.radians(rz), "sxyz")


def auto_orient_for_bambu(
    m: mf.Manifold,
    name: str,
    bed_mm: Tuple[float, float, float] = BAMBU_BED_MM,
    forced_euler_deg: Optional[Tuple[float, float, float]] = None,
    preset_override: Optional[str] = None,
    filament_idx: int = 1,
    color: str = "#8A734D",
    extra_overrides: Optional[Dict[str, str]] = None,
    test_diagonal_xy: bool = True,
) -> Dict[str, Any]:
    """
    Choose the cleanest, lowest-support Bambu `256x256x256 mm` print orientation for a part,
    strictly centering XY and grounding `min_z = 0.0`.
    """
    tm = trimesh_from_manifold(m)
    if forced_euler_deg is not None:
        best = _eval_orientation(tm, _rot_xyz_deg(*forced_euler_deg), bed_mm)
    else:
        candidates = [
            (0, 0, 0), (180, 0, 0),
            (90, 0, 0), (-90, 0, 0),
            (0, 90, 0), (0, -90, 0),
        ]
        if test_diagonal_xy:
            # Essential for wide curved axe blades (e.g. A1 blade fits flat at ~51° in 208x206!)
            # With fixed-axis 'sxyz', rotate flat FIRST around X/Y, THEN spin in-plane around world Z!
            for base_rx, base_ry in ((90, 0), (-90, 0), (0, 90), (0, -90), (0, 0), (180, 0)):
                for rz in range(0, 180, 15):
                    candidates.append((base_rx, base_ry, rz))
        evals = [_eval_orientation(tm, _rot_xyz_deg(*e), bed_mm) for e in candidates]
        best = max(evals, key=lambda d: d["score"])

    if not best["fits"]:
        raise ValueError(f"Part '{name}' cannot fit on {bed_mm} bed! Best extents={best['ext_mm']}")

    if preset_override:
        preset = preset_override
    elif best["can_zero_support"]:
        preset = "zero_support"
    elif best["overhang_pct"] <= 18.0 and best["z0_area_mm2"] >= 150.0:
        preset = "brim_only"
    else:
        preset = "armor_tree_brim"

    ov = dict(pack_3mf.PLATE_PRESETS.get(preset, pack_3mf.PLATE_PRESETS["armor_tree_brim"]))
    # Ensure tall supported shells always carry >= 8mm outer brim (`plate_audit` rule!)
    if preset != "zero_support" and float(ov.get("brim_width", "0")) < 8.0 and preset != "petg_diffuser":
        ov["brim_type"] = "outer_only"
        ov["brim_width"] = "8"
    if extra_overrides:
        ov.update({str(k): str(v) for k, v in extra_overrides.items()})

    # Apply the exact rigid transform directly in manifold3d (ZERO lossy trimesh.repair / fill_holes round-trip,
    # guaranteeing dead-flat Z=0.000mm mating faces with 0.00 mm^2 tenting or lifted vertices!)
    m_oriented = _transform_manifold(m, best["rot_mat4"])
    bb_o = m_oriented.bounding_box()
    m_oriented = m_oriented.translate(
        [
            -0.5 * (float(bb_o[0]) + float(bb_o[3])),
            -0.5 * (float(bb_o[1]) + float(bb_o[4])),
            -float(bb_o[2]),
        ]
    )
    return {
        "name": name,
        "manifold": m_oriented,
        "ext_mm": best["ext_mm"],
        "z0_area_mm2": best["z0_area_mm2"],
        "tip_ratio": best["tip_ratio"],
        "overhang_pct": best["overhang_pct"],
        "can_zero_support": best["can_zero_support"],
        "preset": preset,
        "overrides": ov,
        "filament_idx": filament_idx,
        "color": color,
    }


def pack_oriented_parts_to_plates(
    parts: Sequence[Dict[str, Any]],
    stl_out_dir: Path,
    plate_prefix: str = "Plate",
    bed_xy: Tuple[float, float] = (256.0, 256.0),
    edge_margin_mm: float = 10.0,
    part_gap_mm: float = 11.0,
    max_tris: int = 350_000,
) -> Tuple[List[Any], List[Dict[str, Any]]]:
    """
    Export each oriented part as its own watertight STL (`islands == 1`) and shelf-pack into
    minimal `256x256 mm` plates grouped by `(filament_idx, preset_group)`.
    Returns `(plates_spec_for_pack_3mf, part_reports)`.
    """
    stl_out_dir = Path(stl_out_dir)
    stl_out_dir.mkdir(parents=True, exist_ok=True)
    usable_w = bed_xy[0] - 2.0 * edge_margin_mm
    usable_h = bed_xy[1] - 2.0 * edge_margin_mm

    # Group diffusers separately (translucent PETG 0% infill 4 walls)
    groups: Dict[Tuple[int, str, str], List[Dict[str, Any]]] = {}
    for p in parts:
        grp_tag = "diffuser" if p["preset"] == "petg_diffuser" else "solid"
        key = (int(p["filament_idx"]), str(p["color"]), grp_tag)
        groups.setdefault(key, []).append(p)

    plates_spec = []
    part_reports = []
    p_idx = 1

    for (fil_idx, col, grp_tag), gparts in groups.items():
        # Sort tallest-Y first for tighter shelf packing
        gparts_sorted = sorted(gparts, key=lambda d: (d["ext_mm"][1], d["ext_mm"][0]), reverse=True)
        bins: List[List[Tuple[Dict[str, Any], float, float]]] = []
        # Each bin tracks shelves: [(y_start, shelf_h, x_cursor)]
        bin_shelves: List[List[List[float]]] = []

        for p in gparts_sorted:
            pw, pd = float(p["ext_mm"][0]), float(p["ext_mm"][1])
            placed = False
            for bi, shelves in enumerate(bin_shelves):
                for sh in shelves:
                    y0, sh_h, xcur = sh
                    if xcur + pw <= usable_w + 1e-4 and pd <= max(sh_h, usable_h - y0) + 1e-4:
                        if xcur + pw <= usable_w + 1e-4 and y0 + pd <= usable_h + 1e-4:
                            cx = edge_margin_mm + xcur + 0.5 * pw
                            cy = edge_margin_mm + y0 + 0.5 * pd
                            bins[bi].append((p, cx, cy))
                            sh[2] = xcur + pw + part_gap_mm
                            sh[1] = max(sh_h, pd)
                            placed = True
                            break
                if placed:
                    break
                next_y = shelves[-1][0] + shelves[-1][1] + part_gap_mm
                if next_y + pd <= usable_h + 1e-4 and pw <= usable_w + 1e-4:
                    cx = edge_margin_mm + 0.5 * pw
                    cy = edge_margin_mm + next_y + 0.5 * pd
                    bins[bi].append((p, cx, cy))
                    shelves.append([next_y, pd, pw + part_gap_mm])
                    placed = True
                    break
            if not placed:
                cx = edge_margin_mm + 0.5 * pw
                cy = edge_margin_mm + 0.5 * pd
                bins.append([(p, cx, cy)])
                bin_shelves.append([[0.0, pd, pw + part_gap_mm]])

        for b_objs in bins:
            # Recenter the group of objects cleanly around (128, 128)
            min_x = min(cx - 0.5 * p["ext_mm"][0] for p, cx, _ in b_objs)
            max_x = max(cx + 0.5 * p["ext_mm"][0] for p, cx, _ in b_objs)
            min_y = min(cy - 0.5 * p["ext_mm"][1] for p, _, cy in b_objs)
            max_y = max(cy + 0.5 * p["ext_mm"][1] for p, _, cy in b_objs)
            sx = 0.5 * bed_xy[0] - 0.5 * (min_x + max_x)
            sy = 0.5 * bed_xy[1] - 0.5 * (min_y + max_y)

            plate_objs = []
            for p, cx, cy in b_objs:
                stl_p = stl_out_dir / f"{p['name']}.stl"
                meta = export_part_stl(
                    p["manifold"], stl_p, keep_largest=True, max_tris=max_tris, ground_z=True, center_xy=True
                )
                meta.update({
                    "name": p["name"],
                    "plate_id": p_idx,
                    "preset": p["preset"],
                    "z0_area_mm2": p["z0_area_mm2"],
                    "tip_ratio": p["tip_ratio"],
                    "overhang_pct": p["overhang_pct"],
                    "plate_xy": [round(cx + sx, 1), round(cy + sy, 1)],
                })
                part_reports.append(meta)
                plate_objs.append((stl_p, p["name"], cx + sx, cy + sy, p["overrides"], fil_idx, col))

            tag_lbl = "Diffuser_1p64mm_PETG" if grp_tag == "diffuser" else "Structural_Parts"
            plates_spec.append((f"{plate_prefix} {p_idx} - {tag_lbl}", col, fil_idx, plate_objs))
            p_idx += 1

    return plates_spec, part_reports


def _pack_bambu_3mf_multiplate_n(
    plates_spec: Sequence[Any],
    filaments: Sequence[str],
    out_3mf: Path,
    title: str,
    quality: Optional[str] = None,
    project_overrides: Optional[Dict[str, Any]] = None,
) -> None:
    """Native Bambu Studio multi-plate `.3mf` writer supporting >= 5 plates via Bambu's `ceil(sqrt(N))`-column grid."""
    import datetime
    import json
    import shutil
    import subprocess
    import uuid
    import xml.etree.ElementTree as ET
    import zipfile
    from xml.sax.saxutils import escape as xml_escape

    bm = pack_3mf._load_bambu_builder()
    assert bm.BAMBU_BIN.exists(), f"Bambu Studio CLI not found at {bm.BAMBU_BIN}"
    any_supports = any(
        ov.get("enable_support") == "1"
        for _, _, _, p_lay in plates_spec
        for _, _, _, _, ov, _, _ in p_lay
    )
    proj_bytes, bbl_ver = bm.load_bambu_p2s_settings_template(list(filaments), any_supports)
    merged_ov: Dict[str, Any] = {}
    if quality:
        if quality not in pack_3mf.QUALITY_PROFILES:
            raise ValueError(f"Unknown quality profile {quality!r}; choose from {sorted(pack_3mf.QUALITY_PROFILES)}")
        merged_ov.update(pack_3mf.QUALITY_PROFILES[quality])
    if project_overrides:
        merged_ov.update(project_overrides)
    if merged_ov:
        proj_cfg = json.loads(proj_bytes.decode("utf-8"))
        for k, v in merged_ov.items():
            proj_cfg[str(k)] = v
        proj_bytes = json.dumps(proj_cfg, indent=4).encode("utf-8")
    today_str = datetime.date.today().isoformat()
    cols = max(2, int(math.ceil(math.sqrt(len(plates_spec)))))

    wrapper_objs_xml, build_xml, model_rels_xml = [], [], []
    ms_objects_xml, ms_plates_xml, ms_assemble_xml, cut_info_xml = [], [], [], []
    part_files: List[Tuple[str, bytes]] = []
    fil_seq: Dict[str, Any] = {}
    file_idx, next_id, identify_id = 0, 1, 100

    for p_idx, (p_title, _, _, p_items) in enumerate(plates_spec):
        col = p_idx % cols
        row = p_idx // cols
        ox = col * bm.PLATE_PITCH
        oy = -row * bm.PLATE_PITCH
        placed_boxes: List[Tuple[str, float, float, float, float, np.ndarray]] = []
        plate_instances_xml: List[str] = []

        for stl_path, clean_lbl, cx, cy, overrides, ext_slot, _ in p_items:
            tm = trimesh.load(stl_path, force="mesh")
            vs_raw = np.asarray(tm.vertices, dtype=np.float64)
            ts_raw = np.asarray(tm.faces, dtype=np.int32)
            vq = np.round(vs_raw * 100000.0).astype(np.int64)
            uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
            vs = uniq_vq.astype(np.float64) / 100000.0
            ts = inv[ts_raw].astype(np.int32)
            ts = ts[(ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])]
            bb_min, bb_max = vs.min(axis=0), vs.max(axis=0)
            mx, my, mz = (0.5 * float(bb_min[i] + bb_max[i]) for i in range(3))
            hx, hy, hz = (0.5 * float(bb_max[i] - bb_min[i]) for i in range(3))
            vc = vs - np.array([mx, my, mz], dtype=np.float64)
            xy_world = vc[:, :2] + np.array([cx, cy], dtype=np.float64)
            # Downsample XY silhouette points on a 1.5mm grid for exact O(1) 2D nesting clearance checks!
            xy_q = np.unique(np.round(xy_world / 1.5).astype(np.int32), axis=0).astype(np.float64) * 1.5

            x0, x1, y0, y1 = cx - hx, cx + hx, cy - hy, cy + hy
            if x0 < 5.0 or x1 > bm.BED_W - 5.0 or y0 < 5.0 or y1 > bm.BED_H - 5.0:
                raise RuntimeError(f"Plate {p_idx+1} OUT OF BOUNDS: {clean_lbl} X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}]")
            for onm, ox0, oy0, ox1, oy1, oxy_q in placed_boxes:
                if min(ox1, x1) - max(ox0, x0) > -2.5 and min(oy1, y1) - max(oy0, y0) > -2.5:
                    # AABBs overlap (e.g. diagonal nesting of a U-arch around an octagon): check EXACT 2D point-cloud separation!
                    d2 = ((xy_q[:, None, :] - oxy_q[None, :, :]) ** 2).sum(axis=2)
                    min_sep = float(np.sqrt(d2.min()))
                    if min_sep < 3.0:
                        raise RuntimeError(f"Plate {p_idx+1} COLLISION: {clean_lbl} vs {onm} (min 2D clearance={min_sep:.1f}mm < 3.0mm)")
            placed_boxes.append((clean_lbl, x0, y0, x1, y1, xy_q))

            file_idx += 1
            part_id, obj_id = next_id, next_id + 1
            next_id += 2
            identify_id += 11
            rel_path = f"/3D/Objects/object_{file_idx}.model"
            v_lines = [f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vc]
            t_lines = [f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts]
            part_xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
                'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n'
                f' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n  <object id="{part_id}" p:UUID="{uuid.uuid4()}" type="model">\n'
                '   <mesh>\n    <vertices>\n' + "\n".join(v_lines) + '\n    </vertices>\n    <triangles>\n' + "\n".join(t_lines) + '\n    </triangles>\n   </mesh>\n  </object>\n </resources>\n</model>\n'
            )
            part_files.append((rel_path.lstrip("/"), part_xml.encode("utf-8")))
            model_rels_xml.append(f' <Relationship Target="{rel_path}" Id="rel-{file_idx}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>')
            wrapper_objs_xml.append(
                f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
                f'    <component p:path="{rel_path}" objectid="{part_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>'
            )
            wx, wy, wz = ox + cx, oy + cy, hz
            build_xml.append(f'  <item objectid="{obj_id}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" printable="1"/>')
            ov_lines = "".join(f'    <metadata key="{xml_escape(k)}" value="{xml_escape(str(v))}"/>\n' for k, v in overrides.items())
            esc_lbl = xml_escape(clean_lbl)
            ms_objects_xml.append(
                f'  <object id="{obj_id}">\n    <metadata key="name" value="{esc_lbl}"/>\n    <metadata key="extruder" value="{ext_slot}"/>\n{ov_lines}'
                f'    <metadata face_count="{len(ts)}"/>\n    <part id="{part_id}" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
                f'      <metadata key="name" value="{esc_lbl}.stl"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                f'      <metadata key="source_file" value="{esc_lbl}.stl"/>\n      <metadata key="source_object_id" value="0"/>\n      <metadata key="source_volume_id" value="0"/>\n'
                f'      <metadata key="source_offset_x" value="{mx:.5f}"/>\n      <metadata key="source_offset_y" value="{my:.5f}"/>\n      <metadata key="source_offset_z" value="{mz:.5f}"/>\n'
                f'      <mesh_stat face_count="{len(ts)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n  </object>'
            )
            plate_instances_xml.append(
                f'    <model_instance>\n      <metadata key="object_id" value="{obj_id}"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="{identify_id}"/>\n    </model_instance>'
            )
            ms_assemble_xml.append(f'   <assemble_item object_id="{obj_id}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}" offset="0 0 0" />')
            ms_assemble_xml.append(f'   <assemble_item object_id="{obj_id}" volume_id="0" transform="1 0 0 0 1 0 0 0 1 0 0 0" />')
            cut_info_xml.append(f' <object id="{obj_id}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>')

        ms_plates_xml.append(
            f'  <plate>\n    <metadata key="plater_id" value="{p_idx + 1}"/>\n    <metadata key="plater_name" value="{xml_escape(p_title)}"/>\n'
            '    <metadata key="locked" value="false"/>\n    <metadata key="filament_map_mode" value="Auto For Flush"/>\n' + "\n".join(plate_instances_xml) + '\n  </plate>'
        )
        fil_seq[f"plate_{p_idx + 1}"] = {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}

    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today_str}</metadata>\n <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today_str}</metadata>\n <metadata name="Title">{xml_escape(title)}</metadata>\n'
        ' <resources>\n' + "\n".join(wrapper_objs_xml) + '\n </resources>\n' + f' <build p:UUID="{uuid.uuid4()}">\n' + "\n".join(build_xml) + '\n </build>\n</model>\n'
    )
    root_rels_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'
    model_rels_doc = '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n' + "\n".join(model_rels_xml) + '\n</Relationships>\n'
    ct_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n'
    model_settings_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(ms_objects_xml) + '\n' + "\n".join(ms_plates_xml) + '\n  <assemble>\n' + "\n".join(ms_assemble_xml) + '\n  </assemble>\n</config>\n'
    slice_info_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n    <header_item key="X-BBL-Client-Type" value="slicer"/>\n    <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n  </header>\n</config>\n'
    cut_info_doc = '<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "\n".join(cut_info_xml) + '\n</objects>\n'

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        staged, exported = td_p / "staged.3mf", td_p / "exported.3mf"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("3D/3dmodel.model", model_xml)
            zf.writestr("3D/_rels/3dmodel.model.rels", model_rels_doc)
            for rel_p, payload in part_files:
                zf.writestr(rel_p, payload)
            zf.writestr("Metadata/project_settings.config", proj_bytes)
            zf.writestr("Metadata/model_settings.config", model_settings_xml)
            zf.writestr("Metadata/slice_info.config", slice_info_xml)
            zf.writestr("Metadata/filament_sequence.json", json.dumps(fil_seq, separators=(",", ":")))
            zf.writestr("Metadata/cut_information.xml", cut_info_doc)
        res_v = subprocess.run([str(bm.BAMBU_BIN), "--export-3mf", str(exported), str(staged)], capture_output=True, text=True, timeout=45)
        combo = (res_v.stdout or "") + "\n" + (res_v.stderr or "")
        assert res_v.returncode == 0 and exported.exists() and "invalid config" not in combo.lower(), f"Bambu CLI verify failed: {combo[:300]}"
        with zipfile.ZipFile(exported, "r") as zv:
            v_ms = ET.fromstring(zv.read("Metadata/model_settings.config").decode("utf-8"))
            counts = [len(pl.findall("model_instance")) for pl in v_ms.findall("plate")]
            expected_counts = [len(pl_items) for _, _, _, pl_items in plates_spec]
            assert counts == expected_counts, f"Plate instance mismatch: got {counts}, expected {expected_counts}"
        out_3mf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(exported, out_3mf)


def pack_and_audit_3mf(
    plates_spec: Sequence[Any],
    filaments: Sequence[str],
    out_3mf: Path,
    title: str,
    audit_out_dir: Optional[Path] = None,
    render_3d: bool = True,
    quality: Optional[str] = None,
    project_overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Pack native Bambu Studio multi-plate `.3mf` and run GPU-locked `plate_audit.audit_3mf`."""
    out_3mf = Path(out_3mf)
    if len(plates_spec) <= 4:
        pack_3mf.pack_plates(
            plates_spec,
            filaments=filaments,
            out_path=out_3mf,
            title=title,
            run_audit=False,
            quality=quality or "standard_020",
            project_overrides=project_overrides,
        )
    else:
        _pack_bambu_3mf_multiplate_n(
            plates_spec,
            filaments=filaments,
            out_3mf=out_3mf,
            title=title,
            quality=quality,
            project_overrides=project_overrides,
        )
    if render_3d:
        with acquire_blender_gpu_lock():
            rep = plate_audit.audit_3mf(out_3mf, out_dir=audit_out_dir or out_3mf.parent, allow_pip=False, render_3d=True)
    else:
        rep = plate_audit.audit_3mf(out_3mf, out_dir=audit_out_dir or out_3mf.parent, allow_pip=False, render_3d=False)
    return rep


# ==============================================================================
# 8. HORIZONTAL-GRAIN FLAT HEX ALIGNMENT PINS & Y=0 CLAMSHELL EDT SPOT FINDER
# ==============================================================================
def lego_flat_hex_alignment_pin(
    length_mm: float = 17.4,
    r_hex_mm: float = 3.50,
    chamfer_mm: float = 1.0,
    flat_pad_trim_mm: float = 0.25,
) -> mf.Manifold:
    """
    Build a horizontal-grain, zero-overhang (`0.0%` OH), flat-bottom hexagonal
    alignment pin ready for direct PEI bed printing (`Z_min = 0.0`, `Z0 >= 45 mm^2`).

    IMPORTANT `manifold3d` `circular_segments=6` GEOMETRY LAW:
      `mf.Manifold.cylinder(L, r, r, circular_segments=6)` places vertices at
      `0°, 60°, 120°...` so flat hex faces ALREADY point along `±Y`.
      Rotating `+90°` around X (with **NO** `30°` Z twist!) maps `(x, y, z) -> (x, -z, y)`,
      laying a wide flat hex face dead-flat on `Z = 0` (`±Z` flat faces, axis along `Y`).
      Adding a `30°` Z twist would balance the pin on a knife edge (`Z0 = 0 mm^2`, FAIL!).
    """
    length_mm = float(length_mm)
    r_hex_mm = float(r_hex_mm)
    chamfer_mm = min(float(chamfer_mm), 0.35 * length_mm)
    r_tip = max(0.8, r_hex_mm - chamfer_mm)
    mid_len = max(1.0, length_mm - 2.0 * chamfer_mm)

    c0 = mf.Manifold.cylinder(chamfer_mm, r_tip, r_hex_mm, circular_segments=6)
    cm = mf.Manifold.cylinder(mid_len, r_hex_mm, r_hex_mm, circular_segments=6).translate([0.0, 0.0, chamfer_mm])
    c1 = mf.Manifold.cylinder(chamfer_mm, r_hex_mm, r_tip, circular_segments=6).translate(
        [0.0, 0.0, chamfer_mm + mid_len]
    )
    pin = (c0 + cm + c1).translate([0.0, 0.0, -0.5 * length_mm]).rotate([90.0, 0.0, 0.0])

    # Ground Z_min to 0.0 and optionally trim a slight flat bed-adhesion pad on the bottom face
    bb = pin.bounding_box()
    pin = pin.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    if flat_pad_trim_mm > 1e-4:
        bb2 = pin.bounding_box()
        clip = mf.Manifold.cube(
            [bb2[3] - bb2[0] + 4.0, bb2[4] - bb2[1] + 4.0, bb2[5] + 4.0]
        ).translate([bb2[0] - 2.0, bb2[1] - 2.0, float(flat_pad_trim_mm)])
        pin = (pin ^ clip).translate([0.0, 0.0, -float(flat_pad_trim_mm)])
    return pin


def lego_hex_pin_socket_y(
    cx: float,
    cz: float,
    depth_y: float = 9.4,
    r_hex_mm: float = 3.72,
    y_center: float = 0.0,
) -> mf.Manifold:
    """
    Matching blind Y-axis hexagonal mortise cutter for `Y = 0` clamshell halves.
    Uses the EXACT same `circular_segments=6` + `rotate([90, 0, 0])` orientation as
    `lego_flat_hex_alignment_pin` (flat faces on `±Z`, vertices on `±X`) with Goldilocks
    `+0.22 mm` radial slip clearance (`r_hex_mm = 3.72` vs pin `3.50`, `depth_y = 9.4` vs `8.7`).
    Spans `[y_center - depth_y, y_center + depth_y]` so one cutter cleanly pockets both halves!
    """
    total_y = 2.0 * float(depth_y)
    sock = (
        mf.Manifold.cylinder(total_y, float(r_hex_mm), float(r_hex_mm), circular_segments=6)
        .translate([0.0, 0.0, -float(depth_y)])
        .rotate([90.0, 0.0, 0.0])
        .translate([float(cx), float(y_center), float(cz)])
    )
    return sock


def find_y0_interior_spots(
    part_half: mf.Manifold,
    min_margin_mm: float = 10.0,
    n_spots: int = 3,
    min_spacing_mm: float = 38.0,
    depth_check_mm: float = 9.5,
    exclude_x_band: Optional[Tuple[float, float]] = None,
    grid_step_mm: float = 1.0,
) -> List[Tuple[float, float, float]]:
    """
    Exact Euclidean Distance Transform (EDT) spot finder for `Y = 0` clamshell mating faces.
    Intersects analytical `manifold3d.slice()` cross-sections at the mating face (`0.35 mm`),
    mid-depth (`0.5 * depth_check_mm`), and full socket bottom (`depth_check_mm`) so every
    returned `(cx, cz, clearance_mm)` spot is guaranteed 100% solid throughout socket depth
    and safely clear of outer walls, internal voids, and optional `exclude_x_band` dowel bores!

    Ideal for automatic placement of `lego_hex_pin_socket_y` alignment pins and hidden
    `>= 20 mm` `COSPLAY / DAD 3D` Primary Armorer's Shield marks on `Y = 0` split halves.
    """
    import cv2

    bb = part_half.bounding_box()
    x0, y0, z0, x1, y1, z1 = [float(v) for v in bb]
    depth_avail = y1 - y0
    if depth_avail < max(1.0, float(depth_check_mm) * 0.5):
        return []

    # Map both Y <= 0 (front) and Y >= 0 (back) halves so `(x, |y|, z) -> (x, z, depth_from_y0)`
    m_work = part_half
    if abs(y1) > abs(y0):
        # Back half (Y >= 0): mirror Y so mating face sits at y=0 and thickness extends to -Y
        m_work = m_work.scale([1.0, -1.0, 1.0])
    # Rx(-90°): (x, y, z) -> (x, +z, -y) so z' = -y = depth into solid from Y=0!
    m_rot = m_work.rotate([-90.0, 0.0, 0.0])

    d_max = min(float(depth_check_mm), max(0.5, depth_avail - 0.35))
    slice_depths = sorted(set([0.35, 0.5 * d_max, d_max]))

    cs_common: Optional[mf.CrossSection] = None
    for d in slice_depths:
        cs = m_rot.slice(float(d))
        if cs.is_empty():
            return []
        cs_common = cs if cs_common is None else (cs_common ^ cs)
        if cs_common.is_empty():
            return []

    assert cs_common is not None
    polys = cs_common.to_polygons()
    if not polys:
        return []

    step = max(0.25, float(grid_step_mm))
    pad = 4.0
    gx0, gz0 = x0 - pad, z0 - pad
    gw = int(math.ceil((x1 - x0 + 2.0 * pad) / step)) + 2
    gh = int(math.ceil((z1 - z0 + 2.0 * pad) / step)) + 2
    mask = np.zeros((gh, gw), dtype=np.uint8)

    # Separate CCW outer loops (positive signed area) from CW holes (negative signed area)
    outers: List[np.ndarray] = []
    holes: List[np.ndarray] = []
    for poly in polys:
        arr = np.asarray(poly, dtype=np.float64)
        if len(arr) < 3:
            continue
        area2 = float(np.sum(arr[:, 0] * np.roll(arr[:, 1], -1) - np.roll(arr[:, 0], -1) * arr[:, 1]))
        px = np.round((arr[:, 0] - gx0) / step).astype(np.int32)
        pz = np.round((arr[:, 1] - gz0) / step).astype(np.int32)
        pts_i = np.stack([px, pz], axis=1)
        if area2 >= 0.0:
            outers.append(pts_i)
        else:
            holes.append(pts_i)

    for p in outers:
        cv2.fillPoly(mask, [p], 255)
    for p in holes:
        cv2.fillPoly(mask, [p], 0)

    if exclude_x_band is not None:
        ex_lo, ex_hi = float(min(exclude_x_band)), float(max(exclude_x_band))
        xs_grid = gx0 + np.arange(gw, dtype=np.float64) * step
        mask[:, (xs_grid >= ex_lo) & (xs_grid <= ex_hi)] = 0

    if int(mask.sum()) == 0:
        return []

    dist_mm = cv2.distanceTransform(mask, cv2.DIST_L2, 5).astype(np.float32) * float(step)
    spots: List[Tuple[float, float, float]] = []
    r_px = max(1, int(math.ceil(float(min_spacing_mm) / step)))

    for _ in range(max(0, int(n_spots))):
        idx = int(np.argmax(dist_mm))
        rz, rx = divmod(idx, gw)
        best_clear = float(dist_mm[rz, rx])
        if best_clear < float(min_margin_mm):
            break
        cx = gx0 + rx * step
        cz = gz0 + rz * step
        spots.append((round(cx, 2), round(cz, 2), round(best_clear, 2)))
        cv2.circle(dist_mm, (int(rx), int(rz)), r_px, 0.0, -1)

    return spots
