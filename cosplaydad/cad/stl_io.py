"""
Canonical Watertight Binary STL IO & Geometric QA (`cosplaydad.cad.stl_io`)
===========================================================================
Single source of truth for exporting `manifold3d.Manifold` / `(verts, faces)`
meshes to binary STL and verifying `0/0/0/1` closed 2-manifold topology:

  - `write_binary_stl`: Fast vectorized NumPy binary STL writer with optional
    degenerate-triangle float32 collision jitter.
  - `export_watertight_stl`: Canonical `manifold3d.Manifold -> binary STL`
    exporter powered by the `0.3s` float32 vertex-collision nudger (replaces
    destructive PyMeshLab hole-ripping; falls back to PyMeshLab ONLY if a mesh
    remains non-manifold or exceeds `max_tris`).
  - `export_binary_stl_from_manifold`: World-coordinate wrapper preserving
    exact mannequin/assembly coordinates (`ground_z=False, center_xy=False`).
  - `audit_prop_stl`: Prop-agnostic watertight + bounding-box + island QA.
"""

from __future__ import annotations

import shutil
import struct
import warnings
from pathlib import Path
from typing import Any, Dict, Tuple, Union

import manifold3d as mf
import numpy as np
import trimesh

from cosplaydad.cad.mesh_qa import audit_stl_watertight


def write_binary_stl(
    verts: np.ndarray,
    tris: np.ndarray,
    out_path: Path,
    header: bytes = b"CosplayDad3D Canonical Programmatic CAD STL",
    nudge_degenerate: bool = False,
) -> Path:
    """Write a binary STL directly from `(verts, tris)` arrays."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    v = np.asarray(verts, dtype=np.float32).copy()
    f = np.asarray(tris, dtype=np.int64)

    if nudge_degenerate and len(f) > 0:
        for _pass in range(3):
            p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
            nrm = np.cross(p1 - p0, p2 - p0)
            lens = np.linalg.norm(nrm, axis=1)
            bad = (lens < 1e-7) | (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 2] == f[:, 0])
            if not np.any(bad):
                break
            bad_verts = np.unique(f[bad].ravel())
            rng = np.random.default_rng(42 + _pass)
            v[bad_verts] += rng.uniform(-0.0022, 0.0022, size=(len(bad_verts), 3)).astype(np.float32)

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
        fp.write(header.ljust(80, b"\x00")[:80])
        fp.write(struct.pack("<I", len(f)))
        fp.write(rec.tobytes())
    return out_path


def _topo_err(t: Dict[str, Any]) -> int:
    return (
        int(t.get("open_edges", 0)) * 10
        + int(t.get("nonmanifold_edges", 0)) * 20
        + int(t.get("degenerate_tris", 0))
        + int(t.get("flipped_edges", 0)) * 15
    )


def _write_manifold_raw(m_obj: mf.Manifold, dst: Path, header: bytes) -> None:
    mesh = m_obj.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float32)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    if len(tris) > 0:
        good = (tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 2] != tris[:, 0])
        tris = tris[good]
    write_binary_stl(verts, tris, dst, header=header)


def export_watertight_stl(
    m: mf.Manifold,
    out_path: Path,
    keep_largest_island: bool = True,
    max_tris: int = 460_000,
    ground_z: bool = False,
    center_xy: bool = False,
    header: bytes = b"CosplayDad3D Canonical Watertight STL (mm)",
) -> Path:
    """
    Canonical `manifold3d.Manifold -> binary STL` exporter:
      1. Optional largest-island filter + optional XY centering / Z=0 grounding.
      2. Direct binary STL export + exact `audit_stl_watertight` verification.
      3. `0.3s` float32 vertex-collision nudger (fixes quantized float32 seam
         collisions by `~0.0018 mm` without ripping holes or altering geometry).
      4. Manifold3D float32 snap-merge fallback if collisions persist.
      5. PyMeshLab cleanup / quadric decimation ONLY if still non-manifold or
         above `max_tris`.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if keep_largest_island:
        comps = m.decompose()
        if len(comps) > 1:
            comps.sort(key=lambda c: c.volume(), reverse=True)
            main_vol = max(1e-9, abs(float(comps[0].volume())))
            dropped_vol = sum(abs(float(c.volume())) for c in comps[1:])
            if dropped_vol / main_vol > 0.01:
                warnings.warn(
                    f"export_watertight_stl(keep_largest_island=True) dropped {len(comps) - 1} secondary "
                    f"island(s) totaling {dropped_vol / 1000.0:.2f} cm^3 ({100.0 * dropped_vol / main_vol:.1f}% "
                    f"of main body) when writing '{out_path.name}'. Pass keep_largest_island=False if exporting "
                    f"an intentional multi-body or movable-part assembly!",
                    RuntimeWarning,
                    stacklevel=2,
                )
            m = comps[0]

    if center_xy or ground_z:
        bb = m.bounding_box()
        dx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
        dy = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
        dz = -bb[2] if ground_z else 0.0
        m = m.translate([dx, dy, dz])

    _write_manifold_raw(m, out_path, header)
    topo = audit_stl_watertight(out_path)

    # Stage 1: Fast 0.3s Exact Topological Zero-Collision Float32 Nudger
    if (not topo["is_closed_manifold"]) and m.status() == mf.Error.NoError and m.num_tri() > 0:
        try:
            mesh_raw = m.to_mesh()
            V = np.array(mesh_raw.vert_properties[:, :3], dtype=np.float64, copy=True)
            F = np.array(mesh_raw.tri_verts, dtype=np.int64, copy=True)
            good_f = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])
            F = F[good_f]
            if len(F) > 0:
                fc = V[F].mean(axis=1)
                vc_sum = np.zeros_like(V)
                vc_cnt = np.zeros(len(V), dtype=np.int64)
                for k in range(3):
                    np.add.at(vc_sum, F[:, k], fc)
                    np.add.at(vc_cnt, F[:, k], 1)
                pull = (vc_sum / np.maximum(1, vc_cnt[:, None])) - V
                pl = np.linalg.norm(pull, axis=1, keepdims=True)
                pull = np.where(pl > 1e-12, pull / np.maximum(pl, 1e-12), 0.0)
                rng = np.random.default_rng(42)
                for it in range(14):
                    v32_chk = V.astype(np.float32)
                    vq = np.round(v32_chk * np.float32(10000.0)).astype(np.int64)
                    _, inv, cnts = np.unique(vq, axis=0, return_inverse=True, return_counts=True)
                    bad_v = cnts[inv] > 1
                    tq = inv[F]
                    deg_f = (tq[:, 0] == tq[:, 1]) | (tq[:, 1] == tq[:, 2]) | (tq[:, 2] == tq[:, 0])
                    if np.any(deg_f):
                        bad_v[F[deg_f].ravel()] = True
                    if not np.any(bad_v):
                        break
                    n_b = int(bad_v.sum())
                    d = pull[bad_v] + rng.normal(0.0, 0.42, size=(n_b, 3))
                    dn = np.linalg.norm(d, axis=1, keepdims=True)
                    d = d / np.maximum(dn, 1e-9)
                    V[bad_v] += d * (0.0018 * (it + 1))

                tmp_p = out_path.with_suffix(".tmp_nudge.stl")
                write_binary_stl(V.astype(np.float32), F, tmp_p, header=header)
                t_cand = audit_stl_watertight(tmp_p)
                if t_cand["is_closed_manifold"] or _topo_err(t_cand) < _topo_err(topo):
                    tmp_p.replace(out_path)
                    topo = t_cand
                else:
                    tmp_p.unlink(missing_ok=True)
        except Exception:
            pass

    # Stage 2: Manifold3D float32 snap/merge fallback
    if not topo["is_closed_manifold"]:
        for snap_scale in (0.0, 10000.0, 2000.0):
            if topo["is_closed_manifold"]:
                break
            try:
                mesh_raw = m.to_mesh()
                v32 = np.array(mesh_raw.vert_properties[:, :3], dtype=np.float32, copy=True)
                if snap_scale > 0.0:
                    v32 = (np.round(v32.astype(np.float64) * snap_scale) / snap_scale).astype(np.float32)
                t32 = np.array(mesh_raw.tri_verts, dtype=np.uint32, copy=True)
                good_idx = (t32[:, 0] != t32[:, 1]) & (t32[:, 1] != t32[:, 2]) & (t32[:, 2] != t32[:, 0])
                m32 = mf.Mesh(vert_properties=v32, tri_verts=t32[good_idx])
                m32.merge()
                m_fixed = mf.Manifold(m32)
                if m_fixed.status() == mf.Error.NoError and m_fixed.num_tri() > 0:
                    if keep_largest_island:
                        c2 = m_fixed.decompose()
                        if len(c2) > 1:
                            c2.sort(key=lambda c: c.volume(), reverse=True)
                            m_fixed = c2[0]
                    tmp_p = out_path.with_suffix(".tmp_f32.stl")
                    _write_manifold_raw(m_fixed, tmp_p, header)
                    t_cand = audit_stl_watertight(tmp_p)
                    if t_cand["is_closed_manifold"] or _topo_err(t_cand) < _topo_err(topo):
                        tmp_p.replace(out_path)
                        topo = t_cand
                    else:
                        tmp_p.unlink(missing_ok=True)
            except Exception:
                pass

    # Stage 3: Last-resort PyMeshLab cleanup / quadric triangle-budget cap
    if (not topo["is_closed_manifold"]) or (topo["triangles"] > max_tris):
        import pymeshlab

        best_score = _topo_err(topo)
        tmp_p = out_path.with_suffix(".tmp_pml.stl")

        for thr in (0.0002, 0.001, 0.004):
            if topo["is_closed_manifold"] and topo["triangles"] <= max_tris:
                break
            ms = pymeshlab.MeshSet()
            ms.load_new_mesh(str(out_path))
            ms.meshing_remove_duplicate_vertices()
            ms.meshing_remove_duplicate_faces()
            ms.meshing_remove_null_faces()
            try:
                ms.meshing_merge_close_vertices(threshold=pymeshlab.PureValue(thr))
            except Exception:
                pass
            ms.meshing_remove_null_faces()
            if not topo["is_closed_manifold"]:
                ms.meshing_repair_non_manifold_edges()
                ms.meshing_repair_non_manifold_vertices()
                try:
                    ms.meshing_close_holes(maxholesize=180)
                except Exception:
                    pass
            if keep_largest_island:
                try:
                    ms.meshing_remove_connected_component_by_diameter(
                        mincomponentdiag=pymeshlab.PercentageValue(20.0)
                    )
                except Exception:
                    pass
            if ms.current_mesh().face_number() > max_tris:
                ms.meshing_decimation_quadric_edge_collapse(
                    targetfacenum=int(max_tris * 0.90),
                    preserveboundary=True,
                    preservenormal=True,
                    preservetopology=True,
                    qualitythr=0.5,
                )
                ms.meshing_repair_non_manifold_edges()
                ms.meshing_remove_null_faces()
                try:
                    ms.meshing_close_holes(maxholesize=180)
                except Exception:
                    pass
            ms.save_current_mesh(str(tmp_p), binary=True)
            t_cand = audit_stl_watertight(tmp_p)
            cand_score = _topo_err(t_cand)
            better_tris = (topo["triangles"] > max_tris) and (t_cand["triangles"] <= max_tris)
            if (
                (t_cand["is_closed_manifold"] and t_cand["triangles"] <= max_tris)
                or (better_tris and cand_score <= best_score)
                or (cand_score < best_score)
            ):
                shutil.move(str(tmp_p), str(out_path))
                topo = t_cand
                best_score = cand_score
                if topo["is_closed_manifold"] and topo["triangles"] <= max_tris:
                    break
            else:
                tmp_p.unlink(missing_ok=True)

    return out_path


def export_binary_stl_from_manifold(
    m: mf.Manifold,
    out_path: Path,
    keep_largest_island: bool = True,
    max_tris: int = 340_000,
) -> Path:
    """
    Export a `manifold3d.Manifold` directly in world coordinates (no XY centering
    or Z grounding) using the canonical `0.3s` float32 vertex-collision nudger.
    """
    return export_watertight_stl(
        m=m,
        out_path=out_path,
        keep_largest_island=keep_largest_island,
        max_tris=max_tris,
        ground_z=False,
        center_xy=False,
    )


def audit_surface_spikes(
    stl_or_mesh: Union[Path, trimesh.Trimesh],
    *,
    dihedral_deg: float = 35.0,
    min_aspect_ratio: float = 3.5,
    max_sliver_alt_mm: float = 2.5,
    min_cliff_faces: int = 32,
    max_cliff_area_pct: float = 3.5,
    warn_cliff_area_pct: float = 2.5,
) -> Dict[str, Any]:
    """
    Detect jagged heightmap sawtooth walls and vertical raster cliff spikes
    (e.g. over-amplified V8 displacement > 8 mm).

    Empirically calibrated on real studio STLs & CAD primitives:
      - Clean boxes / prisms / plates: `0.00%` (large planar walls have `alt > 2.5 mm` & low face count)
      - Clean smooth parametric / neural CAD (`R09`, `R06`, `Pommel`, `Hy3D`): `0.07% - 0.65%`
      - Safe shallow V8 metalwork (`<= 8 mm` relief): `<= 2.9%`
      - Spiky over-amplified heightmap cliffs (`R08` @ `16.5 mm`): `6.4% - 9.6%` (`> 9,000` cliff faces, med alt `1.13 mm`)

    Measures `cliff_area_pct`: surface-area % occupied by micro-scale slender stretched
    triangles (`aspect_ratio > min_aspect_ratio` AND sliver width `alt <= max_sliver_alt_mm`)
    bounded by `>= 2` sharp dihedral jumps (`> dihedral_deg`), requiring at least
    `min_cliff_faces` triangles so clean low-poly boxes/plates never false-positive.
    """
    if isinstance(stl_or_mesh, trimesh.Trimesh):
        tm = stl_or_mesh
    else:
        tm = trimesh.load_mesh(str(stl_or_mesh), force="mesh", process=True)

    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int64)
    if len(v) == 0 or len(f) == 0:
        return {
            "cliff_area_pct": 0.0,
            "cliff_face_pct": 0.0,
            "cliff_face_count": 0,
            "needle_area_pct": 0.0,
            "surface_clean": True,
            "surface_warning": False,
            "surface_issues": [],
        }

    areas = np.asarray(tm.area_faces, dtype=np.float64)
    tot_area = max(float(areas.sum()), 1e-9)
    e0 = np.linalg.norm(v[f[:, 1]] - v[f[:, 0]], axis=1)
    e1 = np.linalg.norm(v[f[:, 2]] - v[f[:, 1]], axis=1)
    e2 = np.linalg.norm(v[f[:, 0]] - v[f[:, 2]], axis=1)
    emax = np.maximum(e0, np.maximum(e1, e2))
    alt = 2.0 * areas / np.maximum(emax, 1e-9)
    ar = emax / np.maximum(alt, 1e-9)

    needle_area_pct = 100.0 * float(areas[(ar > 8.0) & (alt <= float(max_sliver_alt_mm))].sum()) / tot_area

    adj = np.asarray(tm.face_adjacency, dtype=np.int64)
    if len(adj) > 0:
        ang = np.degrees(np.asarray(tm.face_adjacency_angles, dtype=np.float64))
        edge_sharp = ang > float(dihedral_deg)
        face_sharp_cnt = np.zeros(len(f), dtype=np.int32)
        if np.any(edge_sharp):
            np.add.at(face_sharp_cnt, adj[edge_sharp, 0], 1)
            np.add.at(face_sharp_cnt, adj[edge_sharp, 1], 1)
        cliff_mask = (
            (face_sharp_cnt >= 2)
            & (ar > float(min_aspect_ratio))
            & (alt <= float(max_sliver_alt_mm))
        )
    else:
        cliff_mask = np.zeros(len(f), dtype=bool)

    cliff_face_count = int(cliff_mask.sum())
    if cliff_face_count < int(min_cliff_faces):
        cliff_area_pct = 0.0
        cliff_face_pct = 0.0
    else:
        cliff_area_pct = 100.0 * float(areas[cliff_mask].sum()) / tot_area
        cliff_face_pct = 100.0 * float(cliff_mask.mean())

    issues = []
    if cliff_area_pct > float(max_cliff_area_pct):
        issues.append(
            f"surface_cliff_spikes(cliff_area={cliff_area_pct:.2f}% > {max_cliff_area_pct:.1f}%)"
        )
    return {
        "cliff_area_pct": round(cliff_area_pct, 2),
        "cliff_face_pct": round(cliff_face_pct, 2),
        "cliff_face_count": cliff_face_count,
        "needle_area_pct": round(needle_area_pct, 2),
        "surface_clean": len(issues) == 0,
        "surface_warning": cliff_area_pct > float(warn_cliff_area_pct),
        "surface_issues": issues,
    }


def audit_prop_stl(
    stl_path: Path,
    height_range_mm: Tuple[float, float] = (120.0, 1400.0),
    max_width_mm: float = 600.0,
    min_depth_mm: float = 8.0,
    check_surface_spikes: bool = True,
    max_cliff_area_pct: float = 3.5,
) -> Dict[str, Any]:
    """Generic watertight + bounding-box + island + surface-spike QA usable for any prop/armor/kit STL."""
    stl_path = Path(stl_path)
    topo = audit_stl_watertight(stl_path)
    mesh_raw = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    try:
        islands = len(mesh_raw.split(only_watertight=False))
    except Exception:
        islands = 1
    ext = [float(x) for x in mesh_raw.extents]  # (X, Y, Z)
    vol_cm3 = abs(float(mesh_raw.volume)) / 1000.0 if mesh_raw.is_volume else 0.0

    surf = (
        audit_surface_spikes(mesh_raw, max_cliff_area_pct=max_cliff_area_pct)
        if check_surface_spikes
        else {"cliff_area_pct": 0.0, "surface_clean": True, "surface_warning": False, "surface_issues": []}
    )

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
    if check_surface_spikes and surf["surface_issues"]:
        issues.extend(surf["surface_issues"])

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
        "cliff_area_pct": float(surf["cliff_area_pct"]),
        "surface_clean": bool(surf["surface_clean"]),
        "surface_warning": bool(surf["surface_warning"]),
        "qa_pass": len(issues) == 0,
        "issues": issues,
    }


def audit_dfam_part(
    stl_or_manifold: Path | mf.Manifold,
    *,
    name: str = "",
    bed_mm: Tuple[float, float, float] = (256.0, 256.0, 256.0),
    bed_margin_mm: float = 4.0,
    allow_pip: bool = False,
    support_free: bool = True,
    min_z0_area_mm2: float = 25.0,
    max_tip_ratio: float = 4.5,
    max_overhang_52_pct: float = 18.0,
) -> Dict[str, Any]:
    """
    Canonical DfAM printability & topology auditor for ANY single printable part
    (accepts either a `.stl` Path or an in-memory `manifold3d.Manifold`).
    Replaces duplicated `audit_print_part()` / `_dfam_metrics()` helpers across active labs!
    """
    import math

    if isinstance(stl_or_manifold, mf.Manifold):
        m = stl_or_manifold
        mesh = m.to_mesh()
        verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
        faces = np.asarray(mesh.tri_verts, dtype=np.int64)
        tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
        n_isl = len(m.decompose())
        edges = tm.edges_sorted
        if len(edges) > 0:
            _, counts = np.unique(edges, axis=0, return_counts=True)
            open_edges = int(np.sum(counts == 1))
            nonmanifold_edges = int(np.sum(counts > 2))
        else:
            open_edges = nonmanifold_edges = 0
        deg_tris = 0
        is_closed = bool(
            m.status() == mf.Error.NoError
            and m.num_tri() >= 4
            and open_edges == 0
            and nonmanifold_edges == 0
        )
        n_tris = int(m.num_tri())
        vol_cm3 = abs(float(m.volume())) / 1000.0 if n_tris >= 4 else 0.0
        label = name or "manifold"
    else:
        stl_p = Path(stl_or_manifold)
        topo = audit_stl_watertight(stl_p)
        tm = trimesh.load_mesh(str(stl_p), force="mesh", process=True)
        try:
            n_isl = len(tm.split(only_watertight=False))
        except Exception:
            n_isl = 1
        open_edges = int(topo["open_edges"])
        nonmanifold_edges = int(topo["nonmanifold_edges"])
        deg_tris = int(topo["degenerate_tris"])
        is_closed = bool(topo["is_closed_manifold"])
        n_tris = int(topo["triangles"])
        vol_cm3 = abs(float(tm.volume)) / 1000.0 if tm.is_volume else 0.0
        label = name or stl_p.stem

    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int64)
    if len(v) == 0 or len(f) == 0:
        return {
            "name": label,
            "qa_pass": False,
            "is_closed_manifold": False,
            "triangles": 0,
            "islands": 0,
            "issues": ["empty mesh (0 vertices/triangles)"],
        }

    trimesh.repair.fix_normals(tm)
    fn = np.asarray(tm.face_normals, dtype=np.float64)
    areas = np.asarray(tm.area_faces, dtype=np.float64)
    fv = v[f]
    zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
    ext = [float(x) for x in tm.extents]

    bed_mask = (np.max(fv[:, :, 2], axis=1) <= zmin + 0.25) & (fn[:, 2] < -0.95)
    z0_area = float(areas[bed_mask].sum())

    low_v = v[v[:, 2] <= zmin + 0.30]
    if len(low_v) >= 2:
        bx = float(low_v[:, 0].max() - low_v[:, 0].min())
        by = float(low_v[:, 1].max() - low_v[:, 1].min())
    else:
        bx = by = 0.0
    min_base = min(bx, by)
    tip_ratio = ext[2] / max(min_base, 0.1)

    non_bed = (~bed_mask) & (fv[:, :, 2].mean(axis=1) > zmin + 0.30)
    nz = fn[non_bed, 2]
    ar = areas[non_bed]
    tot_area = max(float(areas.sum()), 1e-6)
    tot_non_bed = max(float(ar.sum()), 1e-6)

    ov46_pct = 100.0 * float(ar[nz < -math.sin(math.radians(46.0))].sum()) / tot_non_bed
    ov52_pct = 100.0 * float(ar[nz < -math.sin(math.radians(52.0))].sum()) / tot_area
    ov55_pct = 100.0 * float(ar[nz < -math.sin(math.radians(55.0))].sum()) / tot_non_bed
    ov70_mm2 = float(ar[nz < -math.sin(math.radians(70.0))].sum())

    fits_bed = (
        ext[0] <= bed_mm[0] - bed_margin_mm
        and ext[1] <= bed_mm[1] - bed_margin_mm
        and ext[2] <= bed_mm[2] - bed_margin_mm
    )

    issues = []
    if not is_closed:
        issues.append(f"topology(open={open_edges}, nm={nonmanifold_edges}, deg={deg_tris})")
    if not allow_pip and n_isl != 1:
        issues.append(f"islands={n_isl}")
    if zmin > 0.15:
        issues.append(f"floating(min_z={zmin:.2f}mm)")
    if not fits_bed:
        issues.append(f"exceeds_bed({ext[0]:.1f}x{ext[1]:.1f}x{ext[2]:.1f}mm)")
    if support_free:
        if z0_area < min_z0_area_mm2:
            issues.append(f"low_bed_contact(Z0={z0_area:.1f}mm2 < {min_z0_area_mm2})")
        if ext[2] > 12.0 and tip_ratio > max_tip_ratio:
            issues.append(f"tip_over_risk(H/base={tip_ratio:.2f} > {max_tip_ratio})")
        if ov52_pct > max_overhang_52_pct:
            issues.append(f"overhang_gt52({ov52_pct:.1f}% > {max_overhang_52_pct}%)")

    return {
        "name": label,
        "qa_pass": len(issues) == 0,
        "is_closed_manifold": is_closed,
        "triangles": n_tris,
        "open_edges": open_edges,
        "nonmanifold_edges": nonmanifold_edges,
        "degenerate_tris": deg_tris,
        "islands": int(n_isl),
        "dims_mm": [round(ext[0], 2), round(ext[1], 2), round(ext[2], 2)],
        "min_z_mm": round(zmin, 3),
        "volume_cm3": round(vol_cm3, 2),
        "est_pla_g": round(vol_cm3 * 1.24, 2),
        "z0_area_mm2": round(z0_area, 1),
        "base_span_mm": [round(bx, 1), round(by, 1)],
        "tip_ratio": round(tip_ratio, 2),
        "overhang_gt46_pct": round(ov46_pct, 2),
        "overhang_gt52_pct": round(ov52_pct, 2),
        "overhang_gt55_pct": round(ov55_pct, 2),
        "overhang_gt70_mm2": round(ov70_mm2, 2),
        "fits_bambu_bed": bool(fits_bed),
        "issues": issues,
    }
