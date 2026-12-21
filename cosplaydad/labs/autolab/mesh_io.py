"""Prop-agnostic watertight STL export and geometric QA for AutoLab."""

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
    p0 = v[f[:, 0]]
    p1 = v[f[:, 1]]
    p2 = v[f[:, 2]]
    nrm = np.cross(p1 - p0, p2 - p0)
    lens = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.divide(nrm, np.maximum(lens, 1e-12)).astype(np.float32)

    rec = np.zeros(len(f), dtype=np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("a", "<u2")]))
    rec["n"] = nrm
    rec["v"][:, 0, :] = p0
    rec["v"][:, 1, :] = p1
    rec["v"][:, 2, :] = p2
    with open(out_path, "wb") as fp:
        hdr = b"CosplayDad3D AutoLab Programmatic CAD STL".ljust(80, b"\x00")[:80]
        fp.write(hdr)
        fp.write(struct.pack("<I", len(f)))
        fp.write(rec.tobytes())


def export_manifold_stl(
    m: mf.Manifold,
    out_path: Path,
    keep_largest_island: bool = True,
    max_tris: int = 460_000,
    ground_z: bool = True,
) -> Path:
    """
    Export a `manifold3d.Manifold` to binary STL centered in XY (grounded at Z=0 if `ground_z`),
    enforcing single connected manifold island, float32 weld cleanup, and quadric cap if needed.
    """
    out_path = Path(out_path)
    if keep_largest_island:
        comps = m.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: c.volume(), reverse=True)
            m = comps[0]

    bb = m.bounding_box()
    cx = 0.5 * (bb[0] + bb[3])
    cy = 0.5 * (bb[1] + bb[4])
    zshift = -bb[2] if ground_z else -0.5 * (bb[2] + bb[5])
    m = m.translate([-cx, -cy, zshift])

    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)

    p0, p1, p2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    areas2 = np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    good = (
        (tris[:, 0] != tris[:, 1])
        & (tris[:, 1] != tris[:, 2])
        & (tris[:, 2] != tris[:, 0])
        & (areas2 > 1e-10)
    )
    tris = tris[good]
    _write_binary_stl(verts, tris, out_path)

    topo = audit_stl_watertight(out_path)
    needs_clean = (not topo["is_closed_manifold"]) or (topo["triangles"] > max_tris)
    if needs_clean:
        import pymeshlab

        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(str(out_path))
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_duplicate_faces()
        ms.meshing_remove_null_faces()
        try:
            ms.meshing_merge_close_vertices(threshold=pymeshlab.PureValue(0.0005))
        except Exception:
            pass
        ms.meshing_remove_null_faces()
        ms.meshing_repair_non_manifold_edges()
        ms.meshing_repair_non_manifold_vertices()
        if keep_largest_island:
            try:
                ms.meshing_remove_connected_component_by_diameter(
                    mincomponentdiag=pymeshlab.PercentageValue(25.0)
                )
            except Exception:
                pass
        try:
            ms.meshing_close_holes(maxholesize=80)
        except Exception:
            pass
        if ms.current_mesh().face_number() > max_tris:
            ms.meshing_decimation_quadric_edge_collapse(
                targetfacenum=int(max_tris * 0.92),
                preserveboundary=True,
                preservenormal=True,
                preservetopology=True,
                qualitythr=0.5,
            )
            ms.meshing_repair_non_manifold_edges()
            ms.meshing_remove_null_faces()
            try:
                ms.meshing_close_holes(maxholesize=80)
            except Exception:
                pass
        ms.save_current_mesh(str(out_path), binary=True)
    return out_path


def audit_prop_stl(
    stl_path: Path,
    height_range_mm: Tuple[float, float] = (120.0, 1400.0),
    max_width_mm: float = 600.0,
    min_depth_mm: float = 8.0,
) -> Dict[str, Any]:
    """Generic watertight + bounding-box QA usable for daggers, axes, swords, shields, helmets, etc."""
    stl_path = Path(stl_path)
    topo = audit_stl_watertight(stl_path)
    mesh_raw = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    try:
        islands = len(mesh_raw.split(only_watertight=False))
    except Exception:
        islands = 1
    ext = [float(x) for x in mesh_raw.extents]  # (X, Y, Z)
    vol_cm3 = abs(float(mesh_raw.volume)) / 1000.0 if mesh_raw.is_volume else 0.0

    issues = []
    if not topo["is_closed_manifold"]:
        issues.append(
            f"topology(open={topo['open_edges']}, nm={topo['nonmanifold_edges']}, deg={topo['degenerate_tris']})"
        )
    if islands != 1:
        issues.append(f"islands={islands}")
    if not (height_range_mm[0] <= ext[2] <= height_range_mm[1]):
        issues.append(f"height={ext[2]:.1f}mm outside [{height_range_mm[0]}, {height_range_mm[1]}]")
    if ext[0] > max_width_mm:
        issues.append(f"width={ext[0]:.1f}mm > {max_width_mm}")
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
        "qa_pass": len(issues) == 0,
        "issues": issues,
    }
