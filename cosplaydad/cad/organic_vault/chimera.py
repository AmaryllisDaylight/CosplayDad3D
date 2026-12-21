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

from cosplaydad.cad.organic_vault.license_gate import DerivativeProvenance, DonorProvenance
from cosplaydad.cad.parts.organic_sculpt import tps_warp_points
from cosplaydad.cad.parts.wearable_armor import export_binary_stl_from_manifold
from cosplaydad.labs.autolab.mesh_io import audit_prop_stl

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
    min_chamfer_pct: float = 12.0,
    min_silhouette_diff_pct: float = 18.0,
    min_substantive_transforms: int = 2,
) -> NoveltyAuditResult:
    """
    Hard Anti-Clone Novelty Gate.

    Merely scaling, rotating, translating, or slapping a tiny logo onto a raw donor
    scan produces `chamfer_pct ~ 0–3%` and FAILS unconditionally. Passing requires:
      - `>= min_substantive_transforms` registered structural transforms (e.g.
        `tps_anatomical_warp`, `spine_twist_bend`, `chimera_splice`, `hardware_fusion`,
        `embercore_hollow`, `battle_scar_carve`), AND
      - Against EVERY raw donor mesh: `chamfer_divergence >= min_chamfer_pct` OR
        (`hausdorff90 >= 25%` AND `silhouette_diff >= min_silhouette_diff_pct`).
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

    if len(substantive) < min_substantive_transforms:
        reasons.append(
            f"Only {len(substantive)} substantive transform(s) logged ({substantive}); "
            f"need >= {min_substantive_transforms} from {sorted(SUBSTANTIVE_TRANSFORMS)}."
        )

    geom_ok = (min_ch >= min_chamfer_pct) or (min_h90 >= 25.0 and min_sil >= min_silhouette_diff_pct)
    if not geom_ok:
        reasons.append(
            f"Geometry too close to raw donor (min_chamfer={min_ch:.1f}% < {min_chamfer_pct}%, "
            f"min_sil_diff={min_sil:.1f}% < {min_silhouette_diff_pct}%, max_sim={max_sim:.1f}%). "
            "Apply stronger anatomical warping, chimera splicing, or hardware fusion!"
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


def export_forged_derivative(
    final_solid: mf.Manifold,
    out_stl: Path,
    donors: Sequence[DonorProvenance | Path | str],
    transforms_applied: Sequence[str],
    hardware_fused: Sequence[str] = (),
    max_tris: int = 340_000,
    notes: str = "",
) -> Tuple[Path, NoveltyAuditResult, Dict[str, Any]]:
    """
    The ONLY sanctioned way to export a donor-derived STL:
      1. Runs the hard Anti-Clone Novelty Gate against all raw donor meshes
         (raises `NoveltyGateError` if too close to any raw scan!).
      2. Exports a guaranteed `0/0/0/1` closed 2-manifold STL via the `0.3s`
         float32 vertex-collision nudger.
      3. Runs `audit_prop_stl` watertight QA and saves full `provenance.json`.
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
    if not audit.passed:
        raise NoveltyGateError(
            "ANTI-CLONE NOVELTY GATE FAILED — refusing to export unmodified donor!\n  - "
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
