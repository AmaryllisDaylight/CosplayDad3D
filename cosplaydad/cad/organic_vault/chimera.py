"""
Mandatory Transformative Mutation Engine & Anti-Clone Novelty Gate (`chimera.py`)
=================================================================================
Enforces the hard @CosplayDad3D design rule in code:
    "WE MUST CHANGE IT — NEVER SHIP A RAW OR TRIVIALLY-SCALED DONOR SCAN."

Provides:
  1. High-impact programmatic mutation operators (`stylize_anatomical_warp`,
     `twist_and_bend_along_spine`, `carve_asymmetric_battle_scars`,
     `splice_chimera_donors`, `fuse_with_hardware`) that turn CC0 museum/nature
     scans into 100% original dark-fantasy creatures, gnarled staffs, & relics.
  2. Scale- and translation-invariant **Anti-Clone Novelty Gate**
     (`verify_transformative_divergence`): computes PCA-aligned 3D surface
     Chamfer/Hausdorff divergence + 3-view orthogonal silhouette diff against
     EVERY raw donor mesh and HARD-FAILS if any output looks too close to an
     unmodified scan (merely scaling, rotating, or translating scores ~0% and
     is rejected with `NoveltyGateError`!).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import manifold3d as mf
import numpy as np
import trimesh
from scipy.spatial import cKDTree

from cosplaydad.cad.gpu_lock import acquire_blender_gpu_lock
from cosplaydad.cad.organic_vault.license_gate import DerivativeProvenance, DonorProvenance
from cosplaydad.cad.parts.organic_sculpt import tps_warp_points
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold

# Substantive structural transforms (trivial scale/rotate/translate do NOT count!)
SUBSTANTIVE_TRANSFORMS = frozenset(
    {
        "tps_anatomical_warp",
        "spine_twist_bend",
        "chimera_splice",
        "battle_scar_carve",
        "hardware_fusion",
        "embercore_hollow",
        "mannequin_conform",
        "kinematic_articulation",
        "runic_engraving",
        "botanical_solidify",
        "organic_relief_stamp",
        "human_anatomy_morph",
    }
)


class NoveltyGateError(ValueError):
    """Raised when a derivative mesh is too similar to a raw donor scan."""


@dataclass
class NoveltyAuditResult:
    passed: bool
    novelty_score_0_100: float
    min_chamfer_divergence_pct: float
    min_hausdorff90_divergence_pct: float
    min_silhouette_diff_pct: float
    max_single_donor_similarity_pct: float
    substantive_transforms: List[str]
    per_donor: List[Dict[str, Any]] = field(default_factory=list)
    reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ==============================================================================
# 1. MESH / MANIFOLD HELPERS (ZERO VOXEL BLUNTING!)
# ==============================================================================
def load_trimesh(path_or_mesh: Path | str | trimesh.Trimesh | mf.Manifold) -> trimesh.Trimesh:
    if isinstance(path_or_mesh, trimesh.Trimesh):
        return path_or_mesh.copy()
    if isinstance(path_or_mesh, mf.Manifold):
        mm = path_or_mesh.to_mesh()
        v = np.asarray(mm.vert_properties, dtype=np.float64)[:, :3]
        f = np.asarray(mm.tri_verts, dtype=np.int64)
        return trimesh.Trimesh(vertices=v, faces=f, process=False)
    loaded = trimesh.load(str(path_or_mesh), force="mesh")
    if isinstance(loaded, trimesh.Scene):
        meshes = [g for g in loaded.dump() if isinstance(g, trimesh.Trimesh) and len(g.faces) > 0]
        return trimesh.util.concatenate(meshes)
    return loaded


def trimesh_to_watertight_manifold(mesh: trimesh.Trimesh) -> mf.Manifold:
    """
    Convert a trimesh into a closed `manifold3d.Manifold` without destructive voxel
    smoothing when already closed; uses watertight `trimesh` hole-fill only if needed.
    """
    m_work = mesh.copy()
    m_work.merge_vertices()
    m_work.remove_unreferenced_vertices()
    v = np.asarray(m_work.vertices, dtype=np.float32)
    f = np.asarray(m_work.faces, dtype=np.uint32)
    cand = mf.Manifold(mf.Mesh(vert_properties=v, tri_verts=f))
    if cand.status() == mf.Error.NoError and cand.num_tri() > 0:
        return cand

    # Attempt light topology cleanup + hole fill before giving up
    trimesh.repair.fix_winding(m_work)
    trimesh.repair.fill_holes(m_work)
    v2 = np.asarray(m_work.vertices, dtype=np.float32)
    f2 = np.asarray(m_work.faces, dtype=np.uint32)
    cand2 = mf.Manifold(mf.Mesh(vert_properties=v2, tri_verts=f2))
    if cand2.status() == mf.Error.NoError and cand2.num_tri() > 0:
        return cand2

    # Fallback: convex-preserved voxel shell via PyMeshLab or level_set only as last resort
    import pymeshlab

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(np.asarray(m_work.vertices, dtype=np.float64), np.asarray(m_work.faces, dtype=np.int32)))
    ms.meshing_repair_non_manifold_edges()
    ms.meshing_repair_non_manifold_vertices()
    ms.meshing_close_holes(maxholesize=120)
    pm = ms.current_mesh()
    cand3 = mf.Manifold(
        mf.Mesh(
            vert_properties=pm.vertex_matrix().astype(np.float32),
            tri_verts=pm.face_matrix().astype(np.uint32),
        )
    )
    if cand3.status() == mf.Error.NoError and cand3.num_tri() > 0:
        return cand3
    raise RuntimeError(f"Could not convert donor mesh to watertight Manifold (status={cand3.status()}).")


# ==============================================================================
# 2. PROGRAMMATIC TRANSFORMATIVE MUTATION OPERATORS
# ==============================================================================
def stylize_anatomical_warp(
    mesh: trimesh.Trimesh,
    flare_x: float = 0.28,
    elongate_y: float = 0.22,
    brow_scowl_z: float = -0.14,
    crown_sweep_z: float = 0.24,
    asymmetry_skew: float = 0.08,
    reg: float = 0.01,
) -> trimesh.Trimesh:
    """
    Apply a 3D Thin-Plate Spline (`tps_warp_points`) anatomical stylization cage
    around a donor skull/creature/sculpture mesh — flaring cheekbones/jaws,
    elongating snouts, sweeping brows into a dark-fantasy scowl, and breaking
    sterile bilateral mirror symmetry.
    """
    m = mesh.copy()
    v = np.asarray(m.vertices, dtype=np.float64)
    lo, hi = v.min(axis=0), v.max(axis=0)
    ctr = 0.5 * (lo + hi)
    half = np.maximum(0.5 * (hi - lo), 1e-4)

    # Normalize to [-1, 1]^3 cage
    vn = (v - ctr) / half

    # 3x3x3 = 27 structured control cage points
    grid = [-1.0, 0.0, 1.0]
    src_pts = np.array([[gx, gy, gz] for gx in grid for gy in grid for gz in grid], dtype=np.float64)
    dst_pts = src_pts.copy()

    for i, (gx, gy, gz) in enumerate(src_pts):
        nx, ny, nz = gx, gy, gz
        # Flare upper-lateral cheeks/brow and taper lower jaw aggressively
        if gz > 0.0:
            nx *= 1.0 + flare_x * (0.7 + 0.3 * abs(gy))
            nz += crown_sweep_z * (0.5 + 0.5 * abs(gx))
        elif gz < 0.0:
            nx *= 1.0 - 0.55 * flare_x
        # Elongate anterior (-Y) snout / muzzle & carve menacing brow scowl
        if gy < 0.0:
            ny *= 1.0 + elongate_y
            if gz > 0.0 and abs(gx) < 0.5:
                nz += brow_scowl_z
        # Subtle organic asymmetry (left/right twist)
        nx += asymmetry_skew * gy * (0.5 + 0.5 * gz)
        nz += 0.5 * asymmetry_skew * gx * gy
        dst_pts[i] = [nx, ny, nz]

    warped_n = tps_warp_points(vn, src_pts, dst_pts, reg=reg)
    m.vertices = warped_n * half + ctr
    return m


def twist_and_bend_along_spine(
    mesh: trimesh.Trimesh,
    twist_deg: float = 110.0,
    bend_x_mm: float = 24.0,
    bend_y_mm: float = 14.0,
    taper_top: float = 0.58,
    flare_base: float = 1.28,
    s_curve_cycles: float = 1.0,
    auto_orient_long_axis_z: bool = False,
) -> trimesh.Trimesh:
    """
    Transform a real photogrammetry tree trunk, branch, root, or bone along a
    sweeping S-curved, spiraled, tapered dark-fantasy staff/prop spine — turning
    a raw Poly Haven fallen log into a custom gnarly sorcerer's crest with real
    scanned wood grain!
    """
    m = mesh.copy()
    v = np.asarray(m.vertices, dtype=np.float64)
    if auto_orient_long_axis_z:
        ext = v.max(axis=0) - v.min(axis=0)
        long_ax = int(np.argmax(ext))
        if long_ax == 0:
            v = np.column_stack([-v[:, 2], v[:, 1], v[:, 0]])
        elif long_ax == 1:
            v = np.column_stack([v[:, 0], -v[:, 2], v[:, 1]])
    z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
    hz = max(z1 - z0, 1e-4)
    t = (v[:, 2] - z0) / hz  # 0 at base -> 1 at crown

    # Smooth radial flare at base + dramatic organic taper toward tip
    radial_scale = flare_base * (1.0 - t) ** 1.4 + taper_top * (t ** 0.85)
    theta = np.deg2rad(twist_deg) * (t ** 1.15)
    cos_t, sin_t = np.cos(theta), np.sin(theta)

    x_s = v[:, 0] * radial_scale
    y_s = v[:, 1] * radial_scale
    x_rot = x_s * cos_t - y_s * sin_t
    y_rot = x_s * sin_t + y_s * cos_t

    # Sweeping sinusoidal S-curve spine offset
    x_off = bend_x_mm * np.sin(math.pi * s_curve_cycles * t) * (0.35 + 0.65 * t)
    y_off = bend_y_mm * np.sin(math.pi * (s_curve_cycles * 0.75) * t + 0.4) * t

    out = np.column_stack([x_rot + x_off, y_rot + y_off, v[:, 2]])
    m.vertices = out
    return m


def carve_asymmetric_battle_scars(
    mesh: trimesh.Trimesh,
    n_scars: int = 3,
    depth_mm: float = 3.2,
    width_mm: float = 4.0,
    seed: int = 42,
) -> trimesh.Trimesh:
    """
    Imprint deterministic, asymmetric diagonal battle-cleave scars / ancient fissures
    into a surface (zero boolean failures — smooth V-groove vertex indentation).
    """
    rng = np.random.default_rng(seed)
    m = mesh.copy()
    v = np.asarray(m.vertices, dtype=np.float64)
    normals = np.asarray(m.vertex_normals, dtype=np.float64)
    lo, hi = v.min(axis=0), v.max(axis=0)
    span = float(np.max(hi - lo))
    ctr = 0.5 * (lo + hi)

    disp = np.zeros(len(v), dtype=np.float64)
    for _ in range(n_scars):
        p0 = ctr + rng.uniform(-0.35, 0.35, size=3) * (hi - lo)
        # Random plane normal + tangent defining finite slash segment
        n_plane = rng.normal(size=3)
        n_plane /= max(np.linalg.norm(n_plane), 1e-6)
        u_dir = rng.normal(size=3)
        u_dir -= np.dot(u_dir, n_plane) * n_plane
        u_dir /= max(np.linalg.norm(u_dir), 1e-6)
        half_len = rng.uniform(0.18, 0.34) * span

        rel = v - p0
        d_plane = np.abs(rel @ n_plane)
        d_along = np.abs(rel @ u_dir)
        in_len = np.clip(1.0 - (d_along / half_len) ** 2, 0.0, 1.0)
        # Crisp V-groove profile
        groove = np.clip(1.0 - d_plane / width_mm, 0.0, 1.0) ** 1.6
        disp -= depth_mm * groove * in_len

    m.vertices = v + normals * disp[:, None]
    return m


def splice_chimera_donors(
    parts_with_transforms: Sequence[Tuple[trimesh.Trimesh | mf.Manifold, Optional[np.ndarray]]],
) -> mf.Manifold:
    """
    Cross-species Chimera Splicer: transform & boolean-union 2+ mutated donor meshes
    into a single watertight manifold3d solid.
    """
    manifolds: List[mf.Manifold] = []
    for item, mat4 in parts_with_transforms:
        if isinstance(item, mf.Manifold):
            m = item
            if mat4 is not None:
                m = m.transform(np.asarray(mat4, dtype=np.float64)[:3, :4].tolist())
        else:
            tm = item.copy()
            if mat4 is not None:
                tm.apply_transform(np.asarray(mat4, dtype=np.float64))
            m = trimesh_to_watertight_manifold(tm)
        if not m.is_empty():
            manifolds.append(m)

    if not manifolds:
        raise ValueError("splice_chimera_donors received no valid geometry.")
    if len(manifolds) == 1:
        return manifolds[0]
    return mf.Manifold.batch_boolean(manifolds, mf.OpType.Add)


def fuse_with_hardware(
    organic_solid: mf.Manifold,
    add_hardware: Sequence[mf.Manifold] = (),
    subtract_cutters: Sequence[mf.Manifold] = (),
) -> mf.Manifold:
    """Fuse mutated organic geometry with crisp CosplayDad3D CAD hardware & bores."""
    parts = [organic_solid, *[p for p in add_hardware if p is not None and not p.is_empty()]]
    fused = mf.Manifold.batch_boolean(parts, mf.OpType.Add) if len(parts) > 1 else parts[0]
    cuts = [c for c in subtract_cutters if c is not None and not c.is_empty()]
    if cuts:
        fused = fused - mf.Manifold.batch_boolean(cuts, mf.OpType.Add)
    return fused


def _blender_solidify_mesh(mesh: trimesh.Trimesh, wall_mm: float = 2.0) -> mf.Manifold:
    """
    Fast C++ Blender 5.2 spike-free Solidify + Voxel Remesh for large multi-leaf
    photogrammetry scans (`> 12k` faces). Uses `EXTRUDE` (`use_even_offset=False`)
    so vertices never miter-spike on razor-thin leaf tips, followed by fine voxel
    remesh + light smooth so overlapping stems/leaves weld into clean printable solids.
    """
    import json
    import subprocess
    import tempfile
    from cosplaydad.config import find_blender_exe

    script = r'''
import json, sys, bpy
cfg = json.loads(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=cfg["in_stl"])
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
wall = float(cfg["wall_mm"])
mod = obj.modifiers.new("Solidify", "SOLIDIFY")
mod.solidify_mode = "EXTRUDE"
mod.use_even_offset = False
mod.use_rim = True
mod.thickness = wall
mod.offset = 0.0
bpy.ops.object.modifier_apply(modifier=mod.name)
# Fine voxel remesh eliminates micro-spikes & welds touching leaf/stem intersections cleanly
rem = obj.modifiers.new("Remesh", "REMESH")
rem.mode = "VOXEL"
rem.voxel_size = max(0.35, min(0.65, wall * 0.25))
rem.use_smooth_shade = False
bpy.ops.object.modifier_apply(modifier=rem.name)
sm = obj.modifiers.new("Smooth", "SMOOTH")
sm.factor = 0.45
sm.iterations = 2
bpy.ops.object.modifier_apply(modifier=sm.name)
if len(obj.data.polygons) > 65000:
    dec = obj.modifiers.new("Decimate", "DECIMATE")
    dec.ratio = 60000.0 / float(len(obj.data.polygons))
    bpy.ops.object.modifier_apply(modifier=dec.name)
tri = obj.modifiers.new("Tri", "TRIANGULATE")
bpy.ops.object.modifier_apply(modifier=tri.name)
bpy.ops.wm.stl_export(filepath=cfg["out_stl"], export_selected_objects=True, ascii_format=False)
'''
    with tempfile.TemporaryDirectory() as td:
        in_p = Path(td) / "in.stl"
        out_p = Path(td) / "out.stl"
        sp = Path(td) / "sol.py"
        mesh.export(str(in_p))
        sp.write_text(script, encoding="utf-8")
        with acquire_blender_gpu_lock():
            res = subprocess.run(
                [find_blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(sp), "--",
                 json.dumps({"in_stl": str(in_p), "out_stl": str(out_p), "wall_mm": float(wall_mm)})],
                capture_output=True, text=True, timeout=120,
            )
        if res.returncode != 0:
            raise RuntimeError(f"Blender solidify failed:\n{res.stderr[-1000:]}")
        out_tm = load_trimesh(out_p)
        m = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(out_tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(out_tm.faces, dtype=np.uint32),
            )
        )
        if m.status() == mf.Error.NoError and m.num_tri() > 0:
            return m
        # Fallback: union each closed component or return repaired manifold
        return trimesh_to_watertight_manifold(out_tm)


def solidify_botanical_donor(
    mesh: trimesh.Trimesh,
    wall_mm: float = 2.0,
    auto_keep_largest_components_min_faces: int = 12,
) -> mf.Manifold:
    """
    Convert paper-thin (`0 mm`) single-sided photogrammetry leaves, flowers, ferns,
    petals, or shells into a 100% closed, watertight, FDM-printable `wall_mm` solid!

    Uses pure NumPy normal-offset + boundary-rim stitching on clean sheets (`<= 12k`
    faces) and automatically accelerates massive multi-leaf photogrammetry plants
    (`> 12k` faces) via headless Blender 5.2 C++ `SOLIDIFY (NON_MANIFOLD)`.
    """
    m = mesh.copy()
    m.merge_vertices()
    m.remove_unreferenced_vertices()

    # If the donor is ALREADY a closed solid manifold, return it directly
    if m.is_watertight:
        try:
            return trimesh_to_watertight_manifold(m)
        except Exception:
            pass

    # Fast C++ Blender path for massive 12k–200k-tri multi-leaf photogrammetry plants
    if len(m.faces) > 12_000:
        return _blender_solidify_mesh(m, wall_mm=wall_mm)

    solids: List[mf.Manifold] = []
    half_w = 0.5 * float(wall_mm)

    # Process connected surface sheets independently so multi-leaf plants solidify cleanly
    comps = m.split(only_watertight=False)
    if not comps:
        comps = [m]

    for comp in comps:
        if len(comp.faces) < auto_keep_largest_components_min_faces:
            continue
        comp.merge_vertices()
        comp.remove_unreferenced_vertices()
        if comp.is_watertight:
            try:
                cm = trimesh_to_watertight_manifold(comp)
                if cm.num_tri() > 0:
                    solids.append(cm)
                    continue
            except Exception:
                pass

        v = np.asarray(comp.vertices, dtype=np.float64)
        f = np.asarray(comp.faces, dtype=np.int64)
        nrm = np.asarray(comp.vertex_normals, dtype=np.float64)
        # Normalize normals safely (fallback to +Z for degenerate vertices)
        nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
        bad = (nlen[:, 0] < 1e-8) | (~np.isfinite(nlen[:, 0]))
        nrm = np.where(bad[:, None], np.array([[0.0, 0.0, 1.0]]), nrm / np.maximum(nlen, 1e-8))

        nv = len(v)
        v_top = v + half_w * nrm
        v_bot = v - half_w * nrm
        v_all = np.vstack([v_top, v_bot])

        # Front faces keep original winding; back faces flip winding
        f_top = f
        f_bot = f[:, [0, 2, 1]] + nv

        # Vectorized boundary half-edge extraction (orders of magnitude faster on 60k+ leaf scans)
        e0 = f[:, [0, 1]]
        e1 = f[:, [1, 2]]
        e2 = f[:, [2, 0]]
        directed = np.vstack([e0, e1, e2])
        undir = np.sort(directed, axis=1)
        # Encode undirected edges into single int64 keys for O(N log N) counting
        max_v = int(nv) + 1
        keys = undir[:, 0].astype(np.int64) * max_v + undir[:, 1].astype(np.int64)
        uniq, inv, counts = np.unique(keys, return_inverse=True, return_counts=True)
        bnd_mask = counts[inv] == 1
        bnd_edges = directed[bnd_mask]

        if len(bnd_edges) > 0:
            a = bnd_edges[:, 0]
            b = bnd_edges[:, 1]
            a_bot = a + nv
            b_bot = b + nv
            rim1 = np.column_stack([a, b_bot, b])
            rim2 = np.column_stack([a, a_bot, b_bot])
            f_all = np.vstack([f_top, f_bot, rim1, rim2])
        else:
            f_all = np.vstack([f_top, f_bot])

        # Try direct closed Manifold (skip slow PyMeshLab fallback per micro-leaf)
        cand = mf.Manifold(
            mf.Mesh(
                vert_properties=v_all.astype(np.float32),
                tri_verts=f_all.astype(np.uint32),
            )
        )
        if cand.status() == mf.Error.NoError and cand.num_tri() > 0:
            solids.append(cand)
            continue

        # Light winding repair fallback if a scanned leaf had inverted face strips
        thick_tm = trimesh.Trimesh(vertices=v_all, faces=f_all, process=False)
        trimesh.repair.fix_winding(thick_tm)
        cand2 = mf.Manifold(
            mf.Mesh(
                vert_properties=np.asarray(thick_tm.vertices, dtype=np.float32),
                tri_verts=np.asarray(thick_tm.faces, dtype=np.uint32),
            )
        )
        if cand2.status() == mf.Error.NoError and cand2.num_tri() > 0:
            solids.append(cand2)

    if not solids:
        # Clean Blender Solidify + Remesh-free fallback if raw scan had non-manifold leaf junctions
        raise RuntimeError("solidify_botanical_donor could not build a closed solid from the input surface.")
    return mf.Manifold.batch_boolean(solids, mf.OpType.Add) if len(solids) > 1 else solids[0]


def sample_organic_heightmap(
    donor_mesh: trimesh.Trimesh,
    grid_u: int = 160,
    grid_v: int = 128,
    projection_axis: str = "z",
    detrend_sigma: float = 5.5,
) -> np.ndarray:
    """
    Extract a high-contrast normalized `[0, 1]` 2D relief heightfield directly from
    the real 3D surface geometry of any CC0 organic scan (tree bark, coral, fossil,
    leaf veins, marble carving).

    Supports:
      - `projection_axis="cylindrical"`: Unwraps 360° around the donor's longest
        principal axis (ideal for real tree trunks, branches, bones, and horns —
        peeling the genuine 3D bark/grain skin seamlessly off the whole log!).
      - `projection_axis="x"|"y"|"z"`: Orthographic top-surface projection.

    Applies high-pass macro-curvature detrending (`h - gaussian_filter(h, sigma)`)
    so curved 3D scans don't waste dynamic range on overall macro slope — 100% of
    the `[0, 1]` depth budget goes straight into crisp scanned ridges and fissures!
    """
    from scipy.ndimage import gaussian_filter

    m = donor_mesh.copy()
    v = np.asarray(m.vertices, dtype=np.float64)
    f = np.asarray(m.faces, dtype=np.int64)
    if len(v) == 0:
        raise ValueError("Cannot extract heightmap from empty mesh.")

    # Dense sample: vertices + face centroids + edge midpoints for crisp micro-relief
    if len(f) > 0:
        v0, v1, v2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
        centroids = (v0 + v1 + v2) / 3.0
        pts = np.vstack([v, centroids])
    else:
        pts = v

    mode = projection_axis.strip().lower()
    periodic_u = False
    if mode == "cylindrical":
        # Align longest extent axis to Z and unwrap (theta, z) -> radius!
        ctr = 0.5 * (pts.min(axis=0) + pts.max(axis=0))
        p_c = pts - ctr
        ext = p_c.max(axis=0) - p_c.min(axis=0)
        long_ax = int(np.argmax(ext))
        other = [ax for ax in (0, 1, 2) if ax != long_ax]
        px, py, pz = p_c[:, other[0]], p_c[:, other[1]], p_c[:, long_ax]
        # Crop middle 76% along trunk length to avoid ragged cut-end caps
        z_lo, z_hi = float(np.percentile(pz, 12)), float(np.percentile(pz, 88))
        keep = (pz >= z_lo) & (pz <= z_hi)
        if np.count_nonzero(keep) > 200:
            px, py, pz = px[keep], py[keep], pz[keep]
        pu = np.arctan2(py, px)  # [-pi, pi]
        pv = pz
        ph = np.hypot(px, py)
        u0, u1 = -math.pi, math.pi
        v0_b, v1_b = float(pv.min()), float(pv.max())
        periodic_u = True
    else:
        ax_map = {"x": (1, 2, 0), "y": (0, 2, 1), "z": (0, 1, 2)}
        iu, iv, ih = ax_map.get(mode, (0, 1, 2))
        pu, pv, ph = pts[:, iu], pts[:, iv], pts[:, ih]
        u0, u1 = float(pu.min()), float(pu.max())
        v0_b, v1_b = float(pv.min()), float(pv.max())

    h0, h1 = float(ph.min()), float(ph.max())
    du = max(u1 - u0, 1e-6)
    dv = max(v1_b - v0_b, 1e-6)
    dh = max(h1 - h0, 1e-6)

    ix = np.clip(((pu - u0) / du * (grid_u - 1)).astype(int), 0, grid_u - 1)
    iy = np.clip(((pv - v0_b) / dv * (grid_v - 1)).astype(int), 0, grid_v - 1)
    hn = (ph - h0) / dh

    hmap = np.full((grid_v, grid_u), -1.0, dtype=np.float64)
    np.maximum.at(hmap, (iy, ix), hn)

    valid = hmap >= 0.0
    if not np.all(valid):
        if not np.any(valid):
            return np.zeros((grid_v, grid_u), dtype=np.float64)
        vy, vx = np.nonzero(valid)
        my, mx = np.nonzero(~valid)
        tree = cKDTree(np.column_stack([vy, vx]))
        _, nn = tree.query(np.column_stack([my, mx]), k=1)
        hmap[my, mx] = hmap[vy[nn], vx[nn]]

    # High-pass macro-curvature detrending so curved trunks/skulls yield crisp fine bark/grain!
    if detrend_sigma > 0.5:
        g_mode = ("nearest", "wrap") if periodic_u else ("nearest", "nearest")
        macro = gaussian_filter(hmap, sigma=detrend_sigma, mode=g_mode)
        detail = hmap - macro
        # Light micro-denoise (sigma=0.6) removes single-pixel sampling spikes while preserving grooves
        detail = gaussian_filter(detail, sigma=0.6, mode=g_mode)
        if float(np.std(detail)) > 1e-5:
            hmap = detail

    # Robust contrast stretch [3%, 97%] so grooves & ridges use full relief_depth_mm
    p_lo, p_hi = float(np.percentile(hmap, 3)), float(np.percentile(hmap, 97))
    if p_hi - p_lo > 1e-6:
        hmap = np.clip((hmap - p_lo) / (p_hi - p_lo), 0.0, 1.0)
    return hmap


def stamp_organic_relief_onto_surface(
    donor_mesh: trimesh.Trimesh,
    target_kind: str = "cylinder",
    relief_depth_mm: float = 2.8,
    base_thickness_mm: float = 3.2,
    radius_mm: float = 24.0,
    height_mm: float = 120.0,
    width_mm: float = 90.0,
    dome_bow_mm: float = 18.0,
    tile_u: int = 1,
    tile_v: int = 1,
    grid_u: int = 160,
    grid_v: int = 128,
    projection_axis: str = "auto",
) -> mf.Manifold:
    """
    Stamp real 3D organic topography extracted from ANY CC0 scan (tree bark,
    fossil ammonite, coral skeleton, leaf veins, marble carving) onto a 100%
    watertight @CosplayDad3D structural surface:
      - `target_kind="cylinder"`: Closed hollow/solid cylindrical sleeve (EmberCore
        staffs, bracers, lanterns, sculptural vases!) with seamless wrap feathering.
      - `target_kind="plate"`: Crisp beveled armor/weapon relief plate (`width_mm × height_mm`).
      - `target_kind="dome"`: Doubly-curved convex shield/pauldron relief shell (`dome_bow_mm`).
    """
    kind = target_kind.strip().lower()
    axis_eff = projection_axis.strip().lower()
    if axis_eff == "auto":
        ext = np.asarray(donor_mesh.extents, dtype=np.float64)
        # Elongated 3D scans (trunks, bones, branches) unwrap cleanly around their spine!
        if kind == "cylinder" or (float(ext.max()) / max(float(ext.min()), 1e-3) > 1.45 and len(donor_mesh.faces) > 2000):
            axis_eff = "cylindrical"
        else:
            axis_eff = "z"

    raw_h = sample_organic_heightmap(donor_mesh, grid_u=grid_u, grid_v=grid_v, projection_axis=axis_eff)

    # Mirror-tile cleanly if tile_u / tile_v > 1 so seams are continuous
    if tile_u > 1:
        mir_u = np.hstack([raw_h, raw_h[:, ::-1]])
        tiled_u = np.tile(mir_u, (1, (tile_u + 1) // 2))[:, : raw_h.shape[1] * tile_u]
        # Resample back to grid_u
        idx_u = np.linspace(0, tiled_u.shape[1] - 1, grid_u).astype(int)
        raw_h = tiled_u[:, idx_u]
    if tile_v > 1:
        mir_v = np.vstack([raw_h, raw_h[::-1, :]])
        tiled_v = np.tile(mir_v, ((tile_v + 1) // 2, 1))[: raw_h.shape[0] * tile_v, :]
        idx_v = np.linspace(0, tiled_v.shape[0] - 1, grid_v).astype(int)
        raw_h = tiled_v[idx_v, :]

    kind = target_kind.strip().lower()
    if kind == "cylinder":
        # Seamless periodic blend across theta=0/2pi seam + crisp end-band feather
        seam_w = max(4, grid_u // 16)
        for k in range(seam_w):
            alpha = 0.5 * (1.0 - math.cos(math.pi * (k + 1) / (seam_w + 1)))
            blended = (1.0 - alpha) * raw_h[:, -1 - k] + alpha * raw_h[:, k]
            raw_h[:, k] = blended
        z_arr = np.linspace(0.0, height_mm, grid_v)
        t_arr = np.linspace(0.0, 2.0 * math.pi, grid_u, endpoint=False)
        # Taper relief cleanly at Z=0 and Z=height_mm for crisp collar seating
        z_env = np.sin(np.pi * np.linspace(0.0, 1.0, grid_v)) ** 0.35
        r_out = radius_mm + relief_depth_mm * (raw_h * z_env[:, None])
        r_in = max(2.0, radius_mm - base_thickness_mm)

        verts: List[List[float]] = []
        # Outer surface [0 .. gv*gu-1], Inner surface [gv*gu .. 2*gv*gu-1]
        for iv in range(grid_v):
            for iu in range(grid_u):
                c, s = math.cos(t_arr[iu]), math.sin(t_arr[iu])
                verts.append([r_out[iv, iu] * c, r_out[iv, iu] * s, z_arr[iv]])
        off = grid_v * grid_u
        for iv in range(grid_v):
            for iu in range(grid_u):
                c, s = math.cos(t_arr[iu]), math.sin(t_arr[iu])
                verts.append([r_in * c, r_in * s, z_arr[iv]])

        tris: List[Tuple[int, int, int]] = []
        for iv in range(grid_v - 1):
            for iu in range(grid_u):
                iu2 = (iu + 1) % grid_u
                a, b = iv * grid_u + iu, iv * grid_u + iu2
                c, d = (iv + 1) * grid_u + iu, (iv + 1) * grid_u + iu2
                # Outer wall (+radial normal)
                tris.append((a, b, d))
                tris.append((a, d, c))
                # Inner wall (-radial normal)
                tris.append((off + a, off + d, off + b))
                tris.append((off + a, off + c, off + d))

        # Bottom cap (iv=0, -Z normal) & Top cap (iv=gv-1, +Z normal)
        for iu in range(grid_u):
            iu2 = (iu + 1) % grid_u
            tris.append((iu, off + iu2, iu2))
            tris.append((iu, off + iu, off + iu2))
            t0 = (grid_v - 1) * grid_u
            tris.append((t0 + iu, t0 + iu2, off + t0 + iu2))
            tris.append((t0 + iu, off + t0 + iu2, off + t0 + iu))

        tm = trimesh.Trimesh(vertices=np.array(verts, dtype=np.float64), faces=np.array(tris, dtype=np.int64), process=False)
        return trimesh_to_watertight_manifold(tm)

    # Plate or Doubly-Curved Dome relief block
    u_lin = np.linspace(-0.5 * width_mm, 0.5 * width_mm, grid_u)
    v_lin = np.linspace(-0.5 * height_mm, 0.5 * height_mm, grid_v)
    uu, vv = np.meshgrid(u_lin, v_lin)
    un = uu / max(0.5 * width_mm, 1e-6)
    vn = vv / max(0.5 * height_mm, 1e-6)

    # Smooth edge margin bevel so stamped organic texture embeds cleanly inside borders
    edge_env = (np.clip(1.0 - un ** 8, 0.0, 1.0) * np.clip(1.0 - vn ** 8, 0.0, 1.0)) ** 0.5
    bow = dome_bow_mm * (1.0 - 0.5 * (un ** 2 + vn ** 2)) if kind == "dome" else np.zeros_like(uu)
    z_front = bow + base_thickness_mm + relief_depth_mm * raw_h * edge_env
    z_back = bow

    pts_front = np.column_stack([uu.ravel(), vv.ravel(), z_front.ravel()])
    pts_back = np.column_stack([uu.ravel(), vv.ravel(), z_back.ravel()])
    v_all = np.vstack([pts_front, pts_back])
    off = grid_u * grid_v

    tris = []
    for iv in range(grid_v - 1):
        for iu in range(grid_u - 1):
            a = iv * grid_u + iu
            b = a + 1
            c = a + grid_u
            d = c + 1
            # Front (+Z)
            tris.append((a, b, d))
            tris.append((a, d, c))
            # Back (-Z)
            tris.append((off + a, off + d, off + b))
            tris.append((off + a, off + c, off + d))

    # Stitch 4 perimeter walls cleanly
    for iu in range(grid_u - 1):
        # Bottom edge (iv=0)
        a, b = iu, iu + 1
        tris.append((a, off + b, b))
        tris.append((a, off + a, off + b))
        # Top edge (iv=gv-1)
        a, b = (grid_v - 1) * grid_u + iu, (grid_v - 1) * grid_u + iu + 1
        tris.append((a, b, off + b))
        tris.append((a, off + b, off + a))
    for iv in range(grid_v - 1):
        # Left edge (iu=0)
        a, c = iv * grid_u, (iv + 1) * grid_u
        tris.append((a, c, off + c))
        tris.append((a, off + c, off + a))
        # Right edge (iu=gu-1)
        a, c = iv * grid_u + (grid_u - 1), (iv + 1) * grid_u + (grid_u - 1)
        tris.append((a, off + c, c))
        tris.append((a, off + a, off + c))

    tm = trimesh.Trimesh(vertices=v_all, faces=np.array(tris, dtype=np.int64), process=False)
    return trimesh_to_watertight_manifold(tm)


# ==============================================================================
# 3. ANTI-CLONE / TRANSFORMATIVE NOVELTY GATE (MATHEMATICAL ENFORCEMENT!)
# ==============================================================================
def _normalize_pca_point_cloud(mesh: trimesh.Trimesh, n_samples: int = 3500, seed: int = 123) -> np.ndarray:
    """
    Sample a deterministic surface point cloud normalized to zero mean, unit RMS
    radius, and canonical PCA principal axes (invariant to translation, uniform
    scale, and arbitrary 3D rotation — only checking up to the 4 proper sign flips).
    """
    rng = np.random.default_rng(seed)
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    faces = np.asarray(mesh.faces, dtype=np.int64)
    if len(faces) == 0:
        raise ValueError("Cannot audit empty mesh.")

    # Area-weighted deterministic triangle surface sampling
    tri_v = verts[faces]
    cross = np.cross(tri_v[:, 1] - tri_v[:, 0], tri_v[:, 2] - tri_v[:, 0])
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    total_area = float(areas.sum())
    if total_area <= 1e-12:
        pts = verts[rng.choice(len(verts), size=n_samples, replace=True)]
    else:
        probs = areas / total_area
        f_idx = rng.choice(len(faces), size=n_samples, replace=True, p=probs)
        r1 = np.sqrt(rng.random(n_samples))[:, None]
        r2 = rng.random(n_samples)[:, None]
        p0, p1, p2 = tri_v[f_idx, 0], tri_v[f_idx, 1], tri_v[f_idx, 2]
        pts = (1.0 - r1) * p0 + (r1 * (1.0 - r2)) * p1 + (r1 * r2) * p2

    pts = pts - pts.mean(axis=0)
    rms = float(np.sqrt(np.mean(np.sum(pts * pts, axis=1))))
    if rms > 1e-9:
        pts = pts / rms

    # Align principal axes via SVD (handles arbitrary rotations!)
    _, _, vt = np.linalg.svd(pts, full_matrices=False)
    aligned = pts @ vt.T
    if np.linalg.det(vt) < 0:
        aligned[:, 2] *= -1.0
    return aligned


def _silhouette_diff_3view(pts_a: np.ndarray, pts_b: np.ndarray, grid_n: int = 64) -> float:
    """Compute mean symmetric 3-view orthogonal silhouette XOR fraction (0..100%)."""
    diffs = []
    # Fixed normalized window [-2.2, 2.2] in unit-RMS coordinates preserves aspect ratio!
    lo, hi = -2.2, 2.2
    for ax0, ax1 in ((0, 1), (0, 2), (1, 2)):
        ga = np.zeros((grid_n, grid_n), dtype=bool)
        gb = np.zeros((grid_n, grid_n), dtype=bool)
        for pts, g in ((pts_a, ga), (pts_b, gb)):
            ix = np.clip(((pts[:, ax0] - lo) / (hi - lo) * (grid_n - 1)).astype(int), 0, grid_n - 1)
            iy = np.clip(((pts[:, ax1] - lo) / (hi - lo) * (grid_n - 1)).astype(int), 0, grid_n - 1)
            g[iy, ix] = True
        union = int(np.logical_or(ga, gb).sum())
        inter = int(np.logical_and(ga, gb).sum())
        iou = (inter / union) if union > 0 else 1.0
        diffs.append((1.0 - iou) * 100.0)
    return float(np.mean(diffs))


def _compare_normalized_clouds(pts_final: np.ndarray, pts_donor: np.ndarray) -> Tuple[float, float, float]:
    """
    Compare PCA-aligned unit-RMS clouds across all 4 proper PCA sign-flip symmetries,
    returning the MINIMUM (most conservative / hardest to fool!) divergence:
      (chamfer_pct, hausdorff90_pct, silhouette_diff_pct)
    """
    flips = [
        np.array([1.0, 1.0, 1.0]),
        np.array([1.0, -1.0, -1.0]),
        np.array([-1.0, 1.0, -1.0]),
        np.array([-1.0, -1.0, 1.0]),
    ]
    tree_d = cKDTree(pts_donor)
    best: Optional[Tuple[float, float, float]] = None
    for sgn in flips:
        pf = pts_final * sgn[None, :]
        d_f2d, _ = tree_d.query(pf, k=1)
        tree_f = cKDTree(pf)
        d_d2f, _ = tree_f.query(pts_donor, k=1)
        chamfer = 0.5 * (float(d_f2d.mean()) + float(d_d2f.mean())) * 100.0
        h90 = max(float(np.percentile(d_f2d, 90)), float(np.percentile(d_d2f, 90))) * 100.0
        sil_diff = _silhouette_diff_3view(pf, pts_donor)
        if best is None or chamfer < best[0]:
            best = (chamfer, h90, sil_diff)
    assert best is not None
    return best


def verify_transformative_divergence(
    final_mesh: Path | str | trimesh.Trimesh | mf.Manifold,
    raw_donor_meshes: Sequence[Path | str | trimesh.Trimesh | mf.Manifold],
    transforms_applied: Sequence[str] = (),
    min_chamfer_pct: float = 6.0,
    min_silhouette_diff_pct: float = 10.0,
    min_substantive_transforms: int = 0,
) -> NoveltyAuditResult:
    """
    Practical "Actually Modified?" Sanity Check.

    Verifies that the exported STL genuinely changed from the raw starting mesh
    (catching untouched copies or trivial scale/rotate-only edits, which score
    `chamfer ~ 0–2%`), without forcing rigid multi-transform label paperwork.
    """
    if not raw_donor_meshes:
        raise ValueError("verify_transformative_divergence requires at least one raw donor mesh.")

    tm_final = load_trimesh(final_mesh)
    pts_final = _normalize_pca_point_cloud(tm_final)

    substantive = sorted({t for t in transforms_applied if t in SUBSTANTIVE_TRANSFORMS})
    per_donor: List[Dict[str, Any]] = []
    reasons: List[str] = []

    min_ch = 999.0
    min_h90 = 999.0
    min_sil = 999.0
    max_sim = 0.0

    for idx, d_in in enumerate(raw_donor_meshes):
        d_label = str(d_in) if isinstance(d_in, (str, Path)) else f"donor_{idx}"
        pts_d = _normalize_pca_point_cloud(load_trimesh(d_in))
        ch, h90, sil = _compare_normalized_clouds(pts_final, pts_d)
        # Conservative similarity estimate (0..100%)
        sim = float(np.clip(100.0 - 0.55 * sil - 1.25 * ch, 0.0, 100.0))
        min_ch = min(min_ch, ch)
        min_h90 = min(min_h90, h90)
        min_sil = min(min_sil, sil)
        max_sim = max(max_sim, sim)
        per_donor.append(
            {
                "donor": d_label,
                "chamfer_divergence_pct": round(ch, 2),
                "hausdorff90_divergence_pct": round(h90, 2),
                "silhouette_diff_pct": round(sil, 2),
                "estimated_similarity_pct": round(sim, 2),
            }
        )

    if min_substantive_transforms > 0 and len(substantive) < min_substantive_transforms:
        reasons.append(
            f"Only {len(substantive)} transform label(s) logged ({substantive}); "
            f"need >= {min_substantive_transforms}."
        )

    geom_ok = (min_ch >= min_chamfer_pct) or (min_h90 >= 18.0 and min_sil >= min_silhouette_diff_pct)
    if not geom_ok:
        reasons.append(
            f"Output looks nearly unmodified vs starting mesh (min_chamfer={min_ch:.1f}% < {min_chamfer_pct}%, "
            f"min_sil_diff={min_sil:.1f}% < {min_silhouette_diff_pct}%, max_sim={max_sim:.1f}%). "
            "Apply a real warp, cut, relief, splice, or CAD hardware fusion before shipping!"
        )

    novelty_score = float(np.clip(100.0 - max_sim, 0.0, 100.0))
    passed = len(reasons) == 0
    return NoveltyAuditResult(
        passed=passed,
        novelty_score_0_100=round(novelty_score, 1),
        min_chamfer_divergence_pct=round(min_ch, 2),
        min_hausdorff90_divergence_pct=round(min_h90, 2),
        min_silhouette_diff_pct=round(min_sil, 2),
        max_single_donor_similarity_pct=round(max_sim, 1),
        substantive_transforms=substantive,
        per_donor=per_donor,
        reasons=reasons,
    )


def check_mesh_modified(
    final_mesh: Path | str | trimesh.Trimesh | mf.Manifold,
    starting_meshes: Sequence[Path | str | trimesh.Trimesh | mf.Manifold],
    min_chamfer_pct: float = 6.0,
    min_silhouette_diff_pct: float = 10.0,
) -> NoveltyAuditResult:
    """Simple alias for `verify_transformative_divergence` focused purely on geometry change."""
    return verify_transformative_divergence(
        final_mesh,
        starting_meshes,
        transforms_applied=(),
        min_chamfer_pct=min_chamfer_pct,
        min_silhouette_diff_pct=min_silhouette_diff_pct,
        min_substantive_transforms=0,
    )


def export_forged_derivative(
    final_solid: mf.Manifold,
    out_stl: Path,
    donors: Sequence[DonorProvenance | Path | str],
    transforms_applied: Sequence[str] = (),
    hardware_fused: Sequence[str] = (),
    max_tris: int = 340_000,
    notes: str = "",
    warn_only: bool = False,
) -> Tuple[Path, NoveltyAuditResult, Dict[str, Any]]:
    """
    Export a modified donor-derived STL with automatic modified-check + watertight QA:
      1. Runs the geometry-diff sanity check against starting donor mesh(es)
         (raises `NoveltyGateError` if unmodified unless `warn_only=True`).
      2. Exports a guaranteed `0/0/0/1` closed 2-manifold STL via the `0.3s`
         float32 vertex-collision nudger.
      3. Runs `audit_prop_stl` watertight QA and saves full `.provenance.json`.
    """
    donor_paths: List[Path] = []
    donor_dicts: List[Dict[str, Any]] = []
    for d in donors:
        if isinstance(d, DonorProvenance):
            donor_paths.append(Path(d.stl_path))
            donor_dicts.append(
                {"donor_id": d.donor_id, "title": d.title, "license": d.license, "source_url": d.source_url}
            )
        else:
            p = Path(d)
            donor_paths.append(p)
            donor_dicts.append({"donor_id": p.stem, "stl_path": str(p)})

    audit = verify_transformative_divergence(
        final_solid,
        donor_paths,
        transforms_applied=transforms_applied,
    )
    if not audit.passed and not warn_only:
        raise NoveltyGateError(
            "MODIFIED SANITY CHECK FAILED — output looks identical to the starting mesh!\n  - "
            + "\n  - ".join(audit.reasons)
        )

    out_stl = Path(out_stl)
    out_stl.parent.mkdir(parents=True, exist_ok=True)
    export_binary_stl_from_manifold(final_solid, out_stl, keep_largest_island=True, max_tris=max_tris)
    qa = audit_prop_stl(out_stl)

    prov = DerivativeProvenance(
        output_name=out_stl.stem,
        output_stl=str(out_stl),
        donors=donor_dicts,
        transforms_applied=list(transforms_applied),
        hardware_fused=list(hardware_fused),
        novelty_audit=audit.to_dict(),
        watertight_qa={k: qa.get(k) for k in ("triangles", "open_edges", "nonmanifold_edges", "degenerate_tris", "islands", "is_closed_manifold")},
        notes=notes,
    )
    prov.save(out_stl.with_suffix(".provenance.json"))
    return out_stl, audit, qa
