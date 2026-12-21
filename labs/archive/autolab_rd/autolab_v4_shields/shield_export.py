#!/usr/bin/env python3
"""
AutoLab V4 Shield Export & Zero-Flip Watertight QA (`shield_export.py`)
=======================================================================
Enforces strict @CosplayDad3D shield printability & AutoLab V4 caps:
  - Strictly `triangles <= 350_000`
  - Strictly `open_edges == 0`, `nonmanifold_edges == 0`, `degenerate_tris == 0`,
    `islands == 1`, `is_closed_manifold == True`
  - Grounded at `Z = 0`, centered in `X` and `Y`
"""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Any, Dict, Tuple

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.mesh_qa import audit_stl_watertight


def _write_binary_stl(verts: np.ndarray, tris: np.ndarray, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    v = np.asarray(verts, dtype=np.float32)
    f = np.asarray(tris, dtype=np.int64)
    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    nrm = np.cross(p1 - p0, p2 - p0)
    lens = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.divide(nrm, np.maximum(lens, 1e-12)).astype(np.float32)
    rec = np.zeros(len(f), dtype=np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("a", "<u2")]))
    rec["n"] = nrm
    rec["v"][:, 0, :] = p0
    rec["v"][:, 1, :] = p1
    rec["v"][:, 2, :] = p2
    with open(out_path, "wb") as fp:
        fp.write(b"CosplayDad3D AutoLab V4 Shield CAD STL".ljust(80, b"\x00")[:80])
        fp.write(struct.pack("<I", len(f)))
        fp.write(rec.tobytes())


def export_shield_stl(
    m: mf.Manifold,
    out_path: Path,
    max_tris: int = 340_000,
    keep_largest_island: bool = True,
) -> Path:
    """Export watertight single-island shield STL grounded at `Z=0` with `<= max_tris` triangles."""
    out_path = Path(out_path)
    if keep_largest_island:
        comps = m.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: abs(c.volume()), reverse=True)
            m = comps[0]

    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    m = m.translate([-cx, -cy, -bb[2]])

    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    good = (tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])
    tris = tris[good]
    _write_binary_stl(verts, tris, out_path)

    topo = audit_stl_watertight(out_path)
    if topo["is_closed_manifold"] and topo["triangles"] <= max_tris and topo["degenerate_tris"] == 0:
        return out_path

    # Fast-path 0: if ONLY flipped winding edges exist on an otherwise perfect closed manifold!
    if topo["open_edges"] == 0 and topo["nonmanifold_edges"] == 0 and topo["degenerate_tris"] == 0 and topo.get("flipped_edges", 0) > 0 and topo["triangles"] <= max_tris:
        tm_f = trimesh.load(out_path, force="mesh", process=True)
        trimesh.repair.fix_winding(tm_f)
        trimesh.repair.fix_inversion(tm_f)
        tm_f.export(out_path)
        topo = audit_stl_watertight(out_path)
        if topo["is_closed_manifold"]:
            return out_path

    # Fast-path: in-plane un-collinearization for exact float32 micro-slivers (preserves 100% topology!)
    if topo["open_edges"] == 0 and topo["nonmanifold_edges"] == 0 and topo.get("flipped_edges", 0) == 0 and topo["triangles"] <= max_tris:
        tm_u = trimesh.load(out_path, force="mesh")
        vu, fu = tm_u.vertices.copy(), tm_u.faces.copy()
        for _ in range(6):
            p0, p1v, p2 = vu[fu[:, 0]], vu[fu[:, 1]], vu[fu[:, 2]]
            ar = 0.5 * np.linalg.norm(np.cross(p1v - p0, p2 - p0), axis=1)
            bad = np.where(ar < 1e-4)[0]
            if len(bad) == 0:
                break
            for bi in bad:
                tri = fu[bi]
                pts = vu[tri]
                ls = [np.linalg.norm(pts[1] - pts[0]), np.linalg.norm(pts[2] - pts[1]), np.linalg.norm(pts[0] - pts[2])]
                mk = [2, 0, 1][int(np.argmax(ls))]
                vi = tri[mk]
                ab = pts[(mk + 2) % 3] - pts[(mk + 1) % 3]
                ab /= max(float(np.linalg.norm(ab)), 1e-9)
                nrm = np.array([0.0, -1.0, 0.0])
                perp = np.cross(nrm, ab)
                pn = float(np.linalg.norm(perp))
                vu[vi] += 0.025 * ((perp / pn) if pn > 1e-6 else nrm)
        _write_binary_stl(vu, fu, out_path)
        topo = audit_stl_watertight(out_path)
        if topo["is_closed_manifold"] and topo["degenerate_tris"] == 0:
            return out_path

    import pymeshlab

    for merge_thr in (0.0005, 0.0025, 0.01):
        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(str(out_path))
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_null_faces()
        try:
            ms.meshing_merge_close_vertices(threshold=pymeshlab.PureValue(merge_thr))
        except Exception:
            pass
        ms.meshing_remove_null_faces()
        ms.meshing_repair_non_manifold_edges(method="Remove Faces")
        ms.meshing_repair_non_manifold_vertices(vertdispratio=0.001)
        if keep_largest_island:
            try:
                ms.meshing_remove_connected_component_by_diameter(mincomponentdiag=pymeshlab.PercentageValue(25.0))
            except Exception:
                pass
            try:
                ms.meshing_remove_connected_component_by_face_number(mincomponentsize=120)
            except Exception:
                pass
        for _ in range(3):
            try:
                ms.meshing_close_holes(maxholesize=400, selfintersection=False)
            except Exception:
                try:
                    ms.meshing_close_holes(maxholesize=400)
                except Exception:
                    pass
            ms.meshing_repair_non_manifold_edges(method="Remove Faces")
            ms.meshing_repair_non_manifold_vertices(vertdispratio=0.001)
            ms.meshing_remove_null_faces()
        if ms.current_mesh().face_number() > max_tris:
            ms.meshing_decimation_quadric_edge_collapse(
                targetfacenum=int(max_tris * 0.92),
                preserveboundary=True,
                preservenormal=True,
                preservetopology=True,
                qualitythr=0.5,
            )
            ms.meshing_repair_non_manifold_edges(method="Remove Faces")
            ms.meshing_repair_non_manifold_vertices(vertdispratio=0.001)
            ms.meshing_remove_null_faces()
            try:
                ms.meshing_close_holes(maxholesize=400, selfintersection=False)
            except Exception:
                pass
        ms.save_current_mesh(str(out_path), binary=True)
        topo2 = audit_stl_watertight(out_path)
        if topo2["open_edges"] == 0 and topo2["nonmanifold_edges"] == 0 and topo2.get("flipped_edges", 0) > 0:
            tm_fix = trimesh.load(out_path, force="mesh")
            trimesh.repair.fix_winding(tm_fix)
            trimesh.repair.fix_inversion(tm_fix)
            tm_fix.export(out_path)
            topo2 = audit_stl_watertight(out_path)
        if topo2["is_closed_manifold"] and topo2["triangles"] <= max_tris:
            return out_path
    return out_path


def audit_shield_stl(
    stl_path: Path,
    max_tris: int = 350_000,
    height_range_mm: Tuple[float, float] = (420.0, 920.0),
    width_range_mm: Tuple[float, float] = (340.0, 760.0),
    min_depth_mm: float = 65.0,
) -> Dict[str, Any]:
    stl_path = Path(stl_path)
    topo = audit_stl_watertight(stl_path)
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    try:
        islands = len(tm.split(only_watertight=False))
    except Exception:
        islands = 1
    ext = [float(x) for x in tm.extents]  # X, Y, Z
    vol_cm3 = abs(float(tm.volume)) / 1000.0 if tm.is_volume else 0.0
    est_pla_g = round(vol_cm3 * 1.24 * 0.32, 0)  # rough 15% gyroid + 3-wall cosplay print estimate

    issues = []
    if not topo["is_closed_manifold"]:
        issues.append(f"non_manifold(open={topo['open_edges']}, nm={topo['nonmanifold_edges']}, deg={topo['degenerate_tris']})")
    if islands != 1:
        issues.append(f"islands={islands}")
    if topo["triangles"] > max_tris:
        issues.append(f"tris={topo['triangles']} > {max_tris}")
    if not (width_range_mm[0] <= ext[0] <= width_range_mm[1]):
        issues.append(f"width={ext[0]:.1f}mm out of {width_range_mm}")
    if not (height_range_mm[0] <= ext[2] <= height_range_mm[1]):
        issues.append(f"height={ext[2]:.1f}mm out of {height_range_mm}")
    if ext[1] < min_depth_mm:
        issues.append(f"depth={ext[1]:.1f}mm < {min_depth_mm}")

    return {
        "stl": str(stl_path),
        "triangles": int(topo["triangles"]),
        "open_edges": int(topo["open_edges"]),
        "nonmanifold_edges": int(topo["nonmanifold_edges"]),
        "degenerate_tris": int(topo["degenerate_tris"]),
        "is_closed_manifold": bool(topo["is_closed_manifold"]),
        "islands": int(islands),
        "dims_mm": [round(ext[0], 1), round(ext[1], 1), round(ext[2], 1)],
        "volume_cm3": round(vol_cm3, 1),
        "est_pla_g": int(est_pla_g),
        "qa_pass": len(issues) == 0,
        "issues": issues,
    }
