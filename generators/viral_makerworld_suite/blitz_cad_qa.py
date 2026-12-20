#!/usr/bin/env python3
"""
Zero-Tripo Viral MakerWorld CAD & Mechanical QA Engine (`blitz_cad_qa.py`)
==========================================================================
Shared local-first CAD conversion, watertightness & collision verification,
multi-object `.3mf` packaging, and pure-NumPy 4-panel studio + cross-section
cutaway renderer (zero GPU lock contention with parallel Blender jobs!).
"""

from __future__ import annotations

from collections import deque
import datetime
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
from typing import Any
import xml.sax.saxutils as saxutils
import zipfile

import build123d as bd
import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree
import trimesh

SUITE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SUITE_DIR.parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from manifold_seal_utils import audit_stl_watertight

STAGING_ROOT = REPO_ROOT / "_local_blitz_staging"
MODELS_ROOT = STAGING_ROOT / "models"

OPENSCAD_EXE = Path(
    os.environ.get("LOCALAPPDATA", r"C:\Users\TUFGaming\AppData\Local")
) / r"Programs\OpenSCAD_Nightly\OpenSCAD-2026.12.05-x86-64\openscad.com"

STAGE_FOLDERS = (
    "02_Paint_And_Finish_Concepts",
    "04_Blender_Working",
    "05_Final_STL_Under500k",
    "06_Bambu_3MF_Profile",
    "MakerWorld_Ready",
)


def init_model_folders(model_slug: str) -> Path:
    """Create standard @cosplaydad3d stage directories inside `_local_blitz_staging/models/<slug>`."""
    root = MODELS_ROOT / model_slug
    for sub in STAGE_FOLDERS:
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def bd_to_manifold(
    shape: Any,
    tol: float = 0.035,
    ang_tol: float = 0.12,
    name: str = "bd_part",
) -> mf.Manifold:
    """
    Tessellate a `build123d` Part/Solid/Compound, weld BREP seams at 0.0001 mm,
    orient outward normals, and assert `manifold3d.Error.NoError`.
    """
    obj = shape.part if hasattr(shape, "part") else shape
    if hasattr(obj, "wrapped") and hasattr(obj, "tessellate"):
        raw_v, raw_t = obj.tessellate(tol, ang_tol)
    else:
        raise TypeError(f"Unsupported build123d object for '{name}': {type(shape)}")

    if not raw_v or not raw_t:
        raise RuntimeError(f"Empty build123d tessellation for '{name}'")

    verts = np.array(
        [
            (float(v.X), float(v.Y), float(v.Z))
            if hasattr(v, "X")
            else (float(v[0]), float(v[1]), float(v[2]))
            for v in raw_v
        ],
        dtype=np.float64,
    )
    tris = np.asarray(raw_t, dtype=np.int64)
    return verts_tris_to_manifold(verts, tris, name=name)


def verts_tris_to_manifold(
    verts: np.ndarray,
    tris: np.ndarray,
    name: str = "mesh_part",
) -> mf.Manifold:
    """Weld vertices at 0.0001 mm grid, ensure positive volume, and construct `mf.Manifold`."""
    verts = np.asarray(verts, dtype=np.float64)
    tris = np.asarray(tris, dtype=np.int64)
    vq = np.round(verts * 10000.0).astype(np.int64)
    _, idx_first, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    v_w = verts[idx_first]
    t_w = inv[tris]

    keep = (t_w[:, 0] != t_w[:, 1]) & (t_w[:, 1] != t_w[:, 2]) & (t_w[:, 2] != t_w[:, 0])
    t_w = t_w[keep]

    v0, v1, v2 = v_w[t_w[:, 0]], v_w[t_w[:, 1]], v_w[t_w[:, 2]]
    vol6 = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))))
    if vol6 < 0.0:
        t_w = t_w[:, [0, 2, 1]]
        vol6 = -vol6
    if vol6 < 1e-5:
        raise RuntimeError(f"Mesh '{name}' has near-zero volume ({vol6 / 6.0:.6f} mm^3)")

    solid = mf.Manifold(
        mf.Mesh(vert_properties=v_w.astype(np.float32), tri_verts=t_w.astype(np.uint32))
    )
    if solid.status() != mf.Error.NoError:
        raise RuntimeError(f"Manifold status error on '{name}': {solid.status()}")
    return solid


def ground_manifold(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    """Place solid cleanly on `Z = 0` build plate, optionally centered at `(0, 0)`."""
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    return m.translate([tx, ty, -bb[2]])


def manifold_to_verts_tris(m: mf.Manifold) -> tuple[np.ndarray, np.ndarray]:
    """Extract welded `(verts_f64, tris_i64)` from a `manifold3d.Manifold`."""
    mesh = m.to_mesh()
    vp = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    tv = np.asarray(mesh.tri_verts, dtype=np.int64)
    vq = np.round(vp * 10000.0).astype(np.int64)
    _, idx_first, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    v_w = vp[idx_first]
    t_w = inv[tv]
    keep = (t_w[:, 0] != t_w[:, 1]) & (t_w[:, 1] != t_w[:, 2]) & (t_w[:, 2] != t_w[:, 0])
    return v_w, t_w[keep]


def write_binary_stl(m: mf.Manifold, stl_path: Path, header_text: str = "CosplayDad3D Viral Blitz") -> tuple[np.ndarray, np.ndarray]:
    """Export `mf.Manifold` to clean binary STL with welded 0.0001 mm vertices."""
    stl_path.parent.mkdir(parents=True, exist_ok=True)
    verts, tris = manifold_to_verts_tris(m)
    # Quantize to 0.0001 mm before float32 cast so audit_stl_watertight sees exact shared vertices
    verts_q = (np.round(verts * 10000.0) / 10000.0).astype(np.float32)
    v0 = verts_q[tris[:, 0]]
    v1 = verts_q[tris[:, 1]]
    v2 = verts_q[tris[:, 2]]
    normals = np.cross(v1 - v0, v2 - v0)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.divide(normals, np.maximum(lens, 1e-12)).astype(np.float32)

    n_tris = len(tris)
    dtype = np.dtype([("n", "<3f4"), ("v0", "<3f4"), ("v1", "<3f4"), ("v2", "<3f4"), ("attr", "<u2")])
    buf = np.zeros(n_tris, dtype=dtype)
    buf["n"] = normals
    buf["v0"] = v0
    buf["v1"] = v1
    buf["v2"] = v2

    hdr = header_text.encode("ascii", errors="ignore")[:79].ljust(80, b"\x00")
    tmp_path = stl_path.with_suffix(".stl.tmp")
    with open(tmp_path, "wb") as fp:
        fp.write(hdr)
        fp.write(struct.pack("<I", n_tris))
        fp.write(buf.tobytes())
    os.replace(tmp_path, stl_path)
    return verts_q.astype(np.float64), tris


def compile_openscad_to_manifold(
    scad_path: Path,
    out_stl_path: Path,
    overrides: dict[str, Any] | None = None,
    timeout_sec: int = 120,
) -> mf.Manifold:
    """Compile an OpenSCAD `.scad` file using OpenSCAD Nightly `--backend=manifold` and load into `mf.Manifold`."""
    if not OPENSCAD_EXE.exists():
        raise FileNotFoundError(f"OpenSCAD Nightly not found at {OPENSCAD_EXE}")
    out_stl_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(OPENSCAD_EXE), "--backend=manifold", "-o", str(out_stl_path)]
    if overrides:
        for k, v in overrides.items():
            if isinstance(v, str):
                cmd.extend(["-D", f'{k}="{v}"'])
            elif isinstance(v, bool):
                cmd.extend(["-D", f"{k}={'true' if v else 'false'}"])
            else:
                cmd.extend(["-D", f"{k}={v}"])
    cmd.append(str(scad_path))
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
    if res.returncode != 0 or not out_stl_path.exists():
        raise RuntimeError(f"OpenSCAD compile failed ({res.returncode}):\n{res.stderr}\n{res.stdout}")
    tm = trimesh.load_mesh(str(out_stl_path), force="mesh")
    m = verts_tris_to_manifold(np.asarray(tm.vertices), np.asarray(tm.faces), name=scad_path.stem)
    # Re-write via our exact quantized binary writer for deterministic vertex welding
    write_binary_stl(m, out_stl_path)
    return m


def _count_connected_islands(n_verts: int, tris: np.ndarray) -> int:
    adj: list[list[int]] = [[] for _ in range(n_verts)]
    for a, b, c in tris:
        ia, ib, ic = int(a), int(b), int(c)
        adj[ia].extend((ib, ic))
        adj[ib].extend((ia, ic))
        adj[ic].extend((ia, ib))
    seen = bytearray(n_verts)
    used = np.zeros(n_verts, dtype=bool)
    used[tris.ravel()] = True
    islands = 0
    for start in np.flatnonzero(used):
        s = int(start)
        if seen[s]:
            continue
        islands += 1
        seen[s] = 1
        q = deque([s])
        while q:
            u = q.popleft()
            for w in adj[u]:
                if not seen[w]:
                    seen[w] = 1
                    q.append(w)
    return islands


def audit_part_stl(
    stl_path: Path,
    expected_islands: int | None = 1,
    min_islands: int = 1,
    min_tris: int = 1200,
    max_tris: int = 480000,
    min_unique_normals: int = 180,
    max_dim_xy: float = 250.0,
    max_dim_z: float = 250.0,
    min_bed_area_mm2: float = 25.0,
) -> dict[str, Any]:
    """
    Comprehensive geometric, topological, and FDM printability gate for an exported STL.
    """
    topo = audit_stl_watertight(stl_path)
    tm = trimesh.load_mesh(str(stl_path), force="mesh")
    verts = np.asarray(tm.vertices, dtype=np.float64)
    tris = np.asarray(tm.faces, dtype=np.int64)

    islands = _count_connected_islands(len(verts), tris)
    bmin = verts.min(axis=0)
    bmax = verts.max(axis=0)
    dims = bmax - bmin

    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    cross = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    total_area_mm2 = float(np.sum(areas))
    vol_mm3 = float(abs(np.sum(np.einsum("ij,ij->i", v0, cross)) / 6.0))
    vol_cm3 = vol_mm3 / 1000.0
    est_grams_pla = round(vol_cm3 * 1.24 * 0.42, 1)  # ~42% effective wall+infill solidity

    normals = np.divide(cross, np.maximum(2.0 * areas[:, None], 1e-12))
    nq = np.round(normals * 100.0).astype(np.int32)
    uniq_normals = int(len(np.unique(nq, axis=0)))

    # Bed contact area: downward-facing triangles within 0.12 mm of min_z
    z_min = float(bmin[2])
    tri_max_z = np.maximum(np.maximum(v0[:, 2], v1[:, 2]), v2[:, 2])
    on_bed = (tri_max_z <= z_min + 0.12) & (normals[:, 2] < -0.85)
    bed_area_mm2 = float(np.sum(areas[on_bed]))

    # Steep unsupported overhang ratio (downward normal.z < -cos(35 deg) = -0.819 above bed, i.e., >55 deg from vertical)
    above_bed = np.minimum(np.minimum(v0[:, 2], v1[:, 2]), v2[:, 2]) > (z_min + 0.6)
    steep_overhang = above_bed & (normals[:, 2] < -0.82)
    steep_overhang_pct = round(100.0 * float(np.sum(areas[steep_overhang])) / max(total_area_mm2, 1.0), 2)

    errors: list[str] = []
    if not topo["is_closed_manifold"]:
        errors.append(
            f"Not closed 2-manifold: open={topo['open_edges']}, nonmanifold={topo['nonmanifold_edges']}, "
            f"deg={topo['degenerate_tris']}, flipped={topo['flipped_edges']}"
        )
    if expected_islands is not None and islands != expected_islands:
        errors.append(f"Expected {expected_islands} island(s), found {islands}")
    elif islands < min_islands:
        errors.append(f"Expected >= {min_islands} islands, found {islands}")
    if not (min_tris <= topo["triangles"] <= max_tris):
        errors.append(f"Triangle count {topo['triangles']} outside [{min_tris}, {max_tris}]")
    if uniq_normals < min_unique_normals:
        errors.append(f"Too boxy/low-detail: unique_normals={uniq_normals} < {min_unique_normals}")
    if abs(z_min) > 0.05:
        errors.append(f"Part not grounded on Z=0 (z_min={z_min:.4f} mm)")
    if dims[0] > max_dim_xy or dims[1] > max_dim_xy or dims[2] > max_dim_z:
        errors.append(f"Exceeds build volume ({dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm)")
    if bed_area_mm2 < min_bed_area_mm2:
        errors.append(f"Insufficient bed adhesion contact area ({bed_area_mm2:.1f} mm^2 < {min_bed_area_mm2} mm^2)")

    return {
        "file": stl_path.name,
        "size_mb": round(stl_path.stat().st_size / (1024 * 1024), 3),
        **topo,
        "islands": islands,
        "dims_mm": [round(float(d), 2) for d in dims],
        "z_min_mm": round(z_min, 4),
        "volume_cm3": round(vol_cm3, 2),
        "est_pla_grams": est_grams_pla,
        "bed_contact_area_mm2": round(bed_area_mm2, 1),
        "unique_normals": uniq_normals,
        "steep_overhang_pct": steep_overhang_pct,
        "fits_a1_mini_180": bool(dims[0] <= 178.0 and dims[1] <= 178.0 and dims[2] <= 178.0),
        "fits_standard_256": bool(dims[0] <= 250.0 and dims[1] <= 250.0 and dims[2] <= 250.0),
        "passed": len(errors) == 0,
        "errors": errors,
    }


def _sample_surface_points(m: mf.Manifold, n_samples: int = 25000, seed: int = 42) -> np.ndarray:
    verts, tris = manifold_to_verts_tris(m)
    v0, v1, v2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    areas = 0.5 * np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1)
    probs = areas / np.maximum(np.sum(areas), 1e-12)
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(tris), size=n_samples, replace=True, p=probs)
    r1 = np.sqrt(rng.random(n_samples))[:, None]
    r2 = rng.random(n_samples)[:, None]
    pts = (1.0 - r1) * v0[idx] + (r1 * (1.0 - r2)) * v1[idx] + (r1 * r2) * v2[idx]
    return pts


def audit_pair_clearance(
    m_a: mf.Manifold,
    m_b: mf.Manifold,
    label_a: str,
    label_b: str,
    min_gap_mm: float = 0.16,
    max_gap_mm: float = 1.50,
) -> dict[str, Any]:
    """
    Mathematically verify ZERO collision (`(m_a ^ m_b).volume() == 0`) AND measure
    surface-to-surface minimum clearance in millimeters for moving/mating parts!
    """
    inter = m_a ^ m_b
    inter_vol_mm3 = float(inter.volume())

    pts_a = _sample_surface_points(m_a, n_samples=24000, seed=101)
    pts_b = _sample_surface_points(m_b, n_samples=24000, seed=202)
    d_ab, _ = cKDTree(pts_b).query(pts_a, k=1)
    d_ba, _ = cKDTree(pts_a).query(pts_b, k=1)
    min_dist = float(min(np.min(d_ab), np.min(d_ba)))
    p01_dist = float(min(np.percentile(d_ab, 0.2), np.percentile(d_ba, 0.2)))

    errors: list[str] = []
    if inter_vol_mm3 > 1e-3:
        errors.append(f"COLLISION between {label_a} and {label_b}: overlap={inter_vol_mm3:.4f} mm^3")
    if min_dist < min_gap_mm - 0.03:
        errors.append(
            f"Clearance too tight between {label_a} and {label_b}: min_gap={min_dist:.3f} mm < {min_gap_mm:.3f} mm (risk of FDM fusion!)"
        )
    if min_dist > max_gap_mm:
        errors.append(
            f"Parts too far apart ({label_a} vs {label_b}): min_gap={min_dist:.3f} mm > {max_gap_mm:.3f} mm"
        )

    return {
        "pair": f"{label_a} <-> {label_b}",
        "intersection_volume_mm3": round(inter_vol_mm3, 5),
        "min_clearance_mm": round(min_dist, 3),
        "p02_clearance_mm": round(p01_dist, 3),
        "target_range_mm": [min_gap_mm, max_gap_mm],
        "passed": len(errors) == 0,
        "errors": errors,
    }


def package_multiobject_3mf(
    stl_paths: list[Path],
    out_3mf_path: Path,
    title: str,
    plate_size_mm: float = 256.0,
    padding_mm: float = 10.0,
    native_bambu: bool = True,
) -> Path:
    """
    Pack verified STLs into a NATIVE Bambu Studio `.3mf` (with Metadata/*.config), via the
    proven writer in scripts/franchises/build_mw100_bambu_3mf.py. That writer round-trips
    through `bambu-studio.exe --export-3mf` and asserts no "invalid config" warning.
    Overflowing parts auto-split onto extra plates. Falls back to the bare writer if
    `native_bambu=False`, `BLITZ_DEFER_NATIVE_3MF=1`, or Bambu Studio is not installed.
    """
    if native_bambu and os.environ.get("BLITZ_DEFER_NATIVE_3MF", "0") != "1":
        fr = SCRIPTS_DIR / "franchises"
        if str(fr) not in sys.path:
            sys.path.insert(0, str(fr))
        try:
            from build_mw100_bambu_3mf import BAMBU_BIN, build_native_multiplate_3mf, pack_group_onto_plates
            if BAMBU_BIN.exists():
                entries = []
                for p in stl_paths:
                    b = trimesh.load_mesh(str(p), force="mesh").bounds
                    entries.append((Path(p), Path(p).stem, float(b[1][0] - b[0][0]), float(b[1][1] - b[0][1]), {}))
                plates = pack_group_onto_plates(title[:40], "#C8C8C8", 1, entries)
                build_native_multiplate_3mf(plates, ["#C8C8C8", "#F2B33D"], Path(out_3mf_path), title)
                return Path(out_3mf_path)
        except ImportError:
            pass
    return _package_bare_3mf(stl_paths, out_3mf_path, title, plate_size_mm, padding_mm)


def _package_bare_3mf(
    stl_paths: list[Path],
    out_3mf_path: Path,
    title: str,
    plate_size_mm: float = 256.0,
    padding_mm: float = 10.0,
) -> Path:
    """
    Fallback: bare geometry-only 3MF (Bambu Studio will show "invalid config" warning).
    """
    out_3mf_path.parent.mkdir(parents=True, exist_ok=True)
    meshes = []
    for p in stl_paths:
        tm = trimesh.load_mesh(str(p), force="mesh")
        verts = np.asarray(tm.vertices, dtype=np.float64)
        tris = np.asarray(tm.faces, dtype=np.int64)
        bmin = verts.min(axis=0)
        bmax = verts.max(axis=0)
        # Center XY locally and ground Z=0
        cx = 0.5 * (bmin[0] + bmax[0])
        cy = 0.5 * (bmin[1] + bmax[1])
        verts_local = verts - np.array([cx, cy, bmin[2]])
        dims = bmax - bmin
        meshes.append((p.stem, verts_local, tris, float(dims[0]), float(dims[1])))

    # Simple shelf bin-packing centered around (128, 128)
    placements: list[tuple[float, float]] = []
    cur_x = 0.0
    cur_y = 0.0
    row_h = 0.0
    max_row_w = plate_size_mm - 24.0
    coords_raw: list[tuple[float, float]] = []
    for _, _, _, w, h in meshes:
        if cur_x > 0.0 and (cur_x + w) > max_row_w:
            cur_x = 0.0
            cur_y += row_h + padding_mm
            row_h = 0.0
        coords_raw.append((cur_x + 0.5 * w, cur_y + 0.5 * h))
        cur_x += w + padding_mm
        row_h = max(row_h, h)

    total_w = max((c[0] + 0.5 * meshes[i][3]) for i, c in enumerate(coords_raw)) if coords_raw else 0.0
    total_h = max((c[1] + 0.5 * meshes[i][4]) for i, c in enumerate(coords_raw)) if coords_raw else 0.0
    off_x = 0.5 * plate_size_mm - 0.5 * total_w
    off_y = 0.5 * plate_size_mm - 0.5 * total_h
    for cx, cy in coords_raw:
        placements.append((cx + off_x, cy + off_y))

    obj_xml_parts: list[str] = []
    build_xml_parts: list[str] = []
    for idx, ((name, verts, tris, _, _), (px, py)) in enumerate(zip(meshes, placements), start=1):
        v_lines = [f'          <vertex x="{v[0]:.4f}" y="{v[1]:.4f}" z="{v[2]:.4f}"/>' for v in verts]
        t_lines = [f'          <triangle v1="{t[0]}" v2="{t[1]}" v3="{t[2]}"/>' for t in tris]
        safe_name = saxutils.escape(name)
        obj_xml_parts.append(
            f'    <object id="{idx}" name="{safe_name}" type="model">\n'
            f'      <mesh>\n'
            f'        <vertices>\n' + "\n".join(v_lines) + "\n        </vertices>\n"
            f'        <triangles>\n' + "\n".join(t_lines) + "\n        </triangles>\n"
            f'      </mesh>\n'
            f'    </object>'
        )
        build_xml_parts.append(
            f'    <item objectid="{idx}" transform="1 0 0 0 1 0 0 0 1 {px:.3f} {py:.3f} 0.000"/>'
        )

    safe_title = saxutils.escape(title)
    model_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        f'  <metadata name="Title">{safe_title}</metadata>\n'
        '  <metadata name="Application">CosplayDad3D Viral MakerWorld Suite</metadata>\n'
        '  <resources>\n'
        + "\n".join(obj_xml_parts)
        + "\n  </resources>\n  <build>\n"
        + "\n".join(build_xml_parts)
        + "\n  </build>\n</model>\n"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        '</Types>\n'
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )

    tmp_3mf = out_3mf_path.with_suffix(".3mf.tmp")
    with zipfile.ZipFile(tmp_3mf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("3D/3dmodel.model", model_xml)
    os.replace(tmp_3mf, out_3mf_path)
    return out_3mf_path


# ===========================================================================
# Pure-NumPy Fast Z-Buffer Studio & Cross-Section Cutaway Renderer (Zero GPU!)
# ===========================================================================
def _rotation_matrix(azim_deg: float, elev_deg: float) -> np.ndarray:
    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    # World Z is UP. Rotate around Z by azim, then tilt around X by (90 - elev)
    ca, sa = math.cos(az), math.sin(az)
    rz = np.array([[ca, -sa, 0.0], [sa, ca, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    tilt = math.radians(90.0 - elev_deg)
    ct, st = math.cos(tilt), math.sin(tilt)
    # Screen X = right, Screen Y = up, Screen Z = towards viewer
    rx = np.array([[1.0, 0.0, 0.0], [0.0, ct, st], [0.0, -st, ct]], dtype=np.float64)
    return rx @ rz


def _rasterize_panel(
    meshes_colored: list[tuple[np.ndarray, np.ndarray, tuple[int, int, int]]],
    width: int,
    height: int,
    azim_deg: float,
    elev_deg: float,
    bg_top: tuple[int, int, int] = (244, 247, 252),
    bg_bot: tuple[int, int, int] = (223, 229, 239),
) -> Image.Image:
    """Fast vectorized barycentric Z-buffer rasterizer with 3-point PBR-like shading (2x AA)."""
    ss = 2
    W, H = width * ss, height * ss
    # Gradient background
    t_grad = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    top_arr = np.array(bg_top, dtype=np.float32)[None, None, :]
    bot_arr = np.array(bg_bot, dtype=np.float32)[None, None, :]
    fb = (top_arr * (1.0 - t_grad) + bot_arr * t_grad) * np.ones((1, W, 1), dtype=np.float32)
    zb = np.full((H, W), -1e30, dtype=np.float32)

    rot = _rotation_matrix(azim_deg, elev_deg)

    all_v_cam = []
    part_tris = []
    for verts, tris, rgb in meshes_colored:
        if len(tris) == 0:
            continue
        vc = verts @ rot.T
        all_v_cam.append(vc)
        part_tris.append((vc, tris, np.array(rgb, dtype=np.float32) / 255.0))

    if not all_v_cam:
        return Image.fromarray(fb.astype(np.uint8)).resize((width, height), Image.Resampling.LANCZOS)

    cat = np.vstack(all_v_cam)
    bmin = cat.min(axis=0)
    bmax = cat.max(axis=0)
    center = 0.5 * (bmin + bmax)
    span_x = max(float(bmax[0] - bmin[0]), 1e-3)
    span_y = max(float(bmax[1] - bmin[1]), 1e-3)
    scale = 0.80 * min(W / span_x, H / span_y)

    # Studio 3-point directional lights in camera space (+Z is towards camera, +Y is up, +X is right)
    key_l = np.array([-0.48, 0.62, 0.62], dtype=np.float32)
    key_l /= np.linalg.norm(key_l)
    fill_l = np.array([0.65, 0.22, 0.73], dtype=np.float32)
    fill_l /= np.linalg.norm(fill_l)
    rim_l = np.array([0.15, 0.82, -0.55], dtype=np.float32)
    rim_l /= np.linalg.norm(rim_l)
    view_v = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    half_v = key_l + view_v
    half_v /= np.linalg.norm(half_v)

    for vc, tris, base_col in part_tris:
        vp = (vc - center) * scale
        sx = vp[:, 0] + 0.5 * W
        sy = 0.5 * H - vp[:, 1]  # Screen Y goes down
        sz = vp[:, 2]

        v0c, v1c, v2c = vc[tris[:, 0]], vc[tris[:, 1]], vc[tris[:, 2]]
        fn = np.cross(v1c - v0c, v2c - v0c).astype(np.float32)
        fn_len = np.linalg.norm(fn, axis=1, keepdims=True)
        valid = fn_len[:, 0] > 1e-10
        if not np.any(valid):
            continue
        fn = fn[valid] / fn_len[valid]
        t_val = tris[valid]

        # Backface cull (keep faces pointing toward camera; flip if minor sliver)
        front = fn[:, 2] >= -0.02
        fn = fn[front]
        t_val = t_val[front]
        if len(t_val) == 0:
            continue

        # Lighting calculation per triangle
        ndotl_key = np.clip(fn @ key_l, 0.0, 1.0)
        ndotl_fill = np.clip(fn @ fill_l, 0.0, 1.0)
        ndotl_rim = np.clip(fn @ rim_l, 0.0, 1.0)
        spec = np.power(np.clip(fn @ half_v, 0.0, 1.0), 28.0)
        hemi = 0.5 + 0.5 * fn[:, 1]

        shade = 0.20 + 0.14 * hemi + 0.54 * ndotl_key + 0.22 * ndotl_fill + 0.16 * ndotl_rim
        tri_rgb = np.clip(
            base_col[None, :] * shade[:, None] + 0.22 * spec[:, None],
            0.0,
            1.0,
        ) * 255.0

        x0, y0, z0 = sx[t_val[:, 0]], sy[t_val[:, 0]], sz[t_val[:, 0]]
        x1, y1, z1 = sx[t_val[:, 1]], sy[t_val[:, 1]], sz[t_val[:, 1]]
        x2, y2, z2 = sx[t_val[:, 2]], sy[t_val[:, 2]], sz[t_val[:, 2]]

        xmin = np.maximum(np.floor(np.minimum(np.minimum(x0, x1), x2)).astype(np.int32), 0)
        xmax = np.minimum(np.ceil(np.maximum(np.maximum(x0, x1), x2)).astype(np.int32), W - 1)
        ymin = np.maximum(np.floor(np.minimum(np.minimum(y0, y1), y2)).astype(np.int32), 0)
        ymax = np.minimum(np.ceil(np.maximum(np.maximum(y0, y1), y2)).astype(np.int32), H - 1)

        denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        ok = (np.abs(denom) > 1e-6) & (xmax >= xmin) & (ymax >= ymin)
        idxs = np.flatnonzero(ok)

        for i in idxs:
            x_lo, x_hi = int(xmin[i]), int(xmax[i])
            y_lo, y_hi = int(ymin[i]), int(ymax[i])
            inv_d = 1.0 / float(denom[i])
            px = np.arange(x_lo, x_hi + 1, dtype=np.float32)[None, :] + 0.5
            py = np.arange(y_lo, y_hi + 1, dtype=np.float32)[:, None] + 0.5

            w0 = ((y1[i] - y2[i]) * (px - x2[i]) + (x2[i] - x1[i]) * (py - y2[i])) * inv_d
            w1 = ((y2[i] - y0[i]) * (px - x2[i]) + (x0[i] - x2[i]) * (py - y2[i])) * inv_d
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not np.any(inside):
                continue
            z_pix = w0 * float(z0[i]) + w1 * float(z1[i]) + w2 * float(z2[i])
            sub_z = zb[y_lo : y_hi + 1, x_lo : x_hi + 1]
            win = inside & (z_pix > sub_z)
            if np.any(win):
                sub_z[win] = z_pix[win]
                sub_fb = fb[y_lo : y_hi + 1, x_lo : x_hi + 1]
                sub_fb[win] = tri_rgb[i]

    img = Image.fromarray(np.clip(fb, 0, 255).astype(np.uint8))
    return img.resize((width, height), Image.Resampling.LANCZOS)


def render_quad_verification_sheet(
    parts: list[tuple[mf.Manifold, tuple[int, int, int], str]],
    out_png_path: Path,
    title: str,
    subtitle: str,
    metrics_lines: list[str],
    cut_axis: str = "y",
    cut_offset: float = 0.0,
) -> Path:
    """
    Render a crisp 1600x1200 4-panel Studio + Internal Mechanism Cutaway verification sheet:
      - Top-Left: 3/4 Isometric Multi-Color Hero View
      - Top-Right: Top-Down Plan / Mechanism View
      - Bottom-Left: Front Elevation View
      - Bottom-Right: 3/4 Mid-Plane Cross-Section Cutaway (revealing internal clearances/gears/threads!)
    """
    out_png_path.parent.mkdir(parents=True, exist_ok=True)

    full_meshes = []
    cut_meshes = []
    big = 1200.0
    if cut_axis.lower() == "x":
        cutter = mf.Manifold.cube([big, big * 2, big * 2], False).translate([cut_offset, -big, -big])
        cut_azim, cut_elev = 25.0, 22.0
    else:
        # Remove front half (Y < cut_offset) so camera looking from -Y sees the cut plane cleanly!
        cutter = mf.Manifold.cube([big * 2, big, big * 2], False).translate([-big, cut_offset - big, -big])
        cut_azim, cut_elev = -18.0, 22.0

    for m_part, rgb, _label in parts:
        m_vis = m_part.simplify(0.035) if m_part.num_tri() > 35000 else m_part
        v, t = manifold_to_verts_tris(m_vis)
        full_meshes.append((v, t, rgb))
        m_cut = m_vis - cutter
        vc, tc = manifold_to_verts_tris(m_cut)
        if len(tc) > 0:
            # Tint cut-plane triangles bright coral/amber so internal wall thickness & gaps pop!
            v0, v1, v2 = vc[tc[:, 0]], vc[tc[:, 1]], vc[tc[:, 2]]
            if cut_axis.lower() == "x":
                on_plane = (
                    (np.abs(v0[:, 0] - cut_offset) < 0.08)
                    & (np.abs(v1[:, 0] - cut_offset) < 0.08)
                    & (np.abs(v2[:, 0] - cut_offset) < 0.08)
                )
            else:
                on_plane = (
                    (np.abs(v0[:, 1] - cut_offset) < 0.08)
                    & (np.abs(v1[:, 1] - cut_offset) < 0.08)
                    & (np.abs(v2[:, 1] - cut_offset) < 0.08)
                )
            if np.any(~on_plane):
                cut_meshes.append((vc, tc[~on_plane], rgb))
            if np.any(on_plane):
                # Slightly lighter/warmer cross-section highlight per part
                cut_rgb = (
                    min(255, int(rgb[0] * 0.35 + 245 * 0.65)),
                    min(255, int(rgb[1] * 0.35 + 135 * 0.65)),
                    min(255, int(rgb[2] * 0.35 + 55 * 0.65)),
                )
                cut_meshes.append((vc, tc[on_plane], cut_rgb))

    pw, ph = 770, 485
    p_iso = _rasterize_panel(full_meshes, pw, ph, azim_deg=-36.0, elev_deg=28.0)
    p_top = _rasterize_panel(full_meshes, pw, ph, azim_deg=0.0, elev_deg=89.5)
    p_front = _rasterize_panel(full_meshes, pw, ph, azim_deg=0.0, elev_deg=4.0)
    p_cut = _rasterize_panel(cut_meshes, pw, ph, azim_deg=cut_azim, elev_deg=cut_elev)

    canvas = Image.new("RGB", (1600, 1200), (19, 24, 34))
    draw = ImageDraw.Draw(canvas)

    try:
        font_h1 = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 30)
        font_sub = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 18)
        font_lbl = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 16)
    except Exception:
        font_h1 = font_sub = font_lbl = ImageFont.load_default()

    draw.text((28, 18), title, fill=(245, 248, 255), font=font_h1)
    draw.text((28, 56), subtitle, fill=(148, 198, 255), font=font_sub)

    panels = [
        (p_iso, 20, 92, "1. 3/4 ISOMETRIC HERO (MULTI-COLOR AMS PREVIEW)"),
        (p_top, 810, 92, "2. TOP-DOWN PLAN & MECHANISM ALIGNMENT"),
        (p_front, 20, 592, "3. FRONT ELEVATION & BED CONTACT PROFILE"),
        (p_cut, 810, 592, f"4. INTERNAL CROSS-SECTION CUTAWAY ({cut_axis.upper()}={cut_offset:.1f}mm)"),
    ]
    for img_p, x, y, caption in panels:
        canvas.paste(img_p, (x, y))
        draw.rectangle([x, y, x + pw, y + 30], fill=(26, 33, 48))
        draw.text((x + 12, y + 6), caption, fill=(230, 238, 252), font=font_lbl)
        draw.rectangle([x, y, x + pw, y + ph], outline=(62, 76, 102), width=2)

    # Bottom QA Telemetry Strip
    draw.rectangle([20, 1092, 1580, 1184], fill=(27, 34, 48), outline=(72, 168, 120), width=2)
    for idx, line in enumerate(metrics_lines[:3]):
        draw.text((34, 1102 + idx * 24), line, fill=(215, 248, 226), font=font_lbl)

    # Part Legend top-right
    lx = 1120
    for idx, (_, rgb, label) in enumerate(parts[:4]):
        bx = lx + (idx % 2) * 230
        by = 22 + (idx // 2) * 28
        draw.rectangle([bx, by, bx + 18, by + 18], fill=rgb, outline=(255, 255, 255))
        draw.text((bx + 25, by - 1), label[:22], fill=(225, 232, 245), font=font_lbl)

    canvas.save(out_png_path, format="PNG", optimize=True)
    return out_png_path
