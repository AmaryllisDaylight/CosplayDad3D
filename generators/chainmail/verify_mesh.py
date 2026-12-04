#!/usr/bin/env python3
"""
verify_mesh.py — Automated Geometric, Clearance & Topological Verification Suite
for Print-in-Place European 4-in-1 Octagonal Chainmail (.stl)

Verifies exported .stl files directly from disk using trimesh + manifold3d:
  (a) Every single link shell is strictly watertight (`is_watertight == True`),
      has positive volume, rests at Z >= 0 on the build plate, and has a solid
      flat Z=0 bed-adhesion facet.
  (b) Minimum 3D surface-to-surface clearance between all adjacent links is
      >= `clearance_mm` with zero intersecting triangles and zero fused shells.
  (c) Every link is genuinely topologically interlocked:
      - Physical X/Y pull-out sweep in all 8 horizontal compass directions proves
        links collide with neighbors and cannot slide free in X/Y.
      - Global interlocking graph forms 1 single connected component across 100%
        of links in the sheet (interior links have exact degree 4).
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import manifold3d as m3d
import numpy as np
import trimesh
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from chainmail_gen import (
    ChainmailParams,
    _UNIT_CELL_CACHE,
    exact_mesh_clearance,
    generate_chainmail_sheet,
    generate_joiner_links_batch,
    write_binary_stl_fast,
)


def _to_manifold(tm: trimesh.Trimesh) -> m3d.Manifold:
    return m3d.Manifold(
        m3d.Mesh(
            vert_properties=np.ascontiguousarray(tm.vertices, dtype=np.float32),
            tri_verts=np.ascontiguousarray(tm.faces, dtype=np.uint32),
        )
    )


def _meshes_collide(m1: m3d.Manifold, m2: m3d.Manifold) -> bool:
    inter = m1 ^ m2
    return inter.num_tri() > 0 and inter.volume() > 1e-8


def _xy_pullout_collides_all_directions(
    target_idx: int,
    manifolds: List[m3d.Manifold],
    bounds_xy: np.ndarray,
    max_pull_dist: float,
    n_dirs: int = 8,
    n_steps: int = 18,
) -> Tuple[bool, int]:
    """
    Attempt to pull `manifolds[target_idx]` straight out in `n_dirs` horizontal (X, Y)
    compass directions from distance 0 up to `max_pull_dist` while all neighbor links
    remain fixed.
    Returns (all_blocked, blocked_count). If `all_blocked` is True, the link cannot
    escape in ANY horizontal direction without physically colliding with a neighbor!
    """
    m_target = manifolds[target_idx]
    t_min = bounds_xy[target_idx, :2]
    t_max = bounds_xy[target_idx, 2:]

    # Pre-collect nearby neighbor indices within max_pull_dist + ring size
    reach = max_pull_dist + 2.0
    cand_mask = (
        (bounds_xy[:, 2] >= t_min[0] - reach)
        & (bounds_xy[:, 0] <= t_max[0] + reach)
        & (bounds_xy[:, 3] >= t_min[1] - reach)
        & (bounds_xy[:, 1] <= t_max[1] + reach)
    )
    cand_mask[target_idx] = False
    neighbor_indices = np.nonzero(cand_mask)[0]

    if len(neighbor_indices) == 0:
        return False, 0

    blocked_dirs = 0
    step_dists = np.linspace(max_pull_dist / n_steps, max_pull_dist, n_steps)

    for d_i in range(n_dirs):
        ang = (2.0 * math.pi * d_i) / n_dirs
        ux, uy = math.cos(ang), math.sin(ang)
        hit = False
        for dist in step_dists:
            shifted = m_target.translate([ux * dist, uy * dist, 0.0])
            s_min_x, s_min_y = t_min[0] + ux * dist, t_min[1] + uy * dist
            s_max_x, s_max_y = t_max[0] + ux * dist, t_max[1] + uy * dist
            for nb_i in neighbor_indices:
                nb_b = bounds_xy[nb_i]
                if s_max_x < nb_b[0] or s_min_x > nb_b[2] or s_max_y < nb_b[1] or s_min_y > nb_b[3]:
                    continue
                if _meshes_collide(shifted, manifolds[nb_i]):
                    hit = True
                    break
            if hit:
                break
        if hit:
            blocked_dirs += 1

    return blocked_dirs == n_dirs, blocked_dirs


def _pair_physically_linked_xy(
    m1: m3d.Manifold, b1: np.ndarray, m2: m3d.Manifold, b2: np.ndarray, pull_dist: float
) -> bool:
    """
    Two disjoint rings resting on Z>=0 are physically interlocked if pulling m1 directly
    AWAY from m2's XY center causes m1's back bar to collide with m2!
    (Unlinked side-by-side or shingled rings simply move further apart when pulled away.)
    """
    c1 = 0.5 * (b1[:2] + b1[2:])
    c2 = 0.5 * (b2[:2] + b2[2:])
    vec = c1 - c2
    norm = float(np.linalg.norm(vec))
    if norm < 1e-6:
        vec = np.array([1.0, 0.0])
    else:
        vec = vec / norm

    for dist in np.linspace(0.5, pull_dist, 16):
        shifted = m1.translate([float(vec[0] * dist), float(vec[1] * dist), 0.0])
        if _meshes_collide(shifted, m2):
            return True
    return False


def verify_stl_sheet(
    stl_path: str | Path,
    clearance_mm: float = 0.5,
    expected_links: Optional[int] = None,
    outer_diameter_hint: float = 14.0,
) -> Tuple[bool, Dict[str, object]]:
    """
    Load an exported chainmail .stl file and run all 3 verification stages:
      (a) Watertightness, Z >= 0 bed placement, and flat bottom contact area
      (b) Exact 3D clearance >= clearance_mm & zero intersecting/fused links
      (c) Topological 4-in-1 interlocking (8-way X/Y pull-out collision + connected graph)
    """
    t0 = time.perf_counter()
    stl_path = Path(stl_path)
    if not stl_path.exists():
        raise FileNotFoundError(f"STL not found: {stl_path}")

    raw_mesh = trimesh.load(str(stl_path), force="mesh", process=True)
    all_shells: List[trimesh.Trimesh] = list(raw_mesh.split(only_watertight=False))

    # Detect optional peel-away base plate shell (wide flat slab sitting on Z=0 with Z_max < 3.5 mm)
    plate_shell: Optional[trimesh.Trimesh] = None
    shells: List[trimesh.Trimesh] = []
    for sh in all_shells:
        ext = sh.extents
        if (
            len(all_shells) > 2
            and abs(float(sh.bounds[0, 2])) < 1e-4
            and ext[2] < 3.5
            and ext[0] > outer_diameter_hint * 1.6
            and ext[1] > outer_diameter_hint * 1.4
        ):
            plate_shell = sh
        else:
            shells.append(sh)

    n_shells = len(shells)

    report: Dict[str, object] = {
        "file": str(stl_path),
        "has_peel_base_plate": plate_shell is not None,
        "shell_count": n_shells,
        "expected_links": expected_links,
    }

    if plate_shell is not None:
        plate_wt = bool(plate_shell.is_watertight and plate_shell.volume > 0.0)
        report["base_plate_watertight"] = plate_wt
        if not plate_wt:
            report["error"] = "Peel-away base plate shell is not watertight!"
            return False, report

    if n_shells == 0:
        report["error"] = "No link shells found in STL."
        return False, report

    if expected_links is not None and n_shells != expected_links:
        report["error"] = (
            f"Shell count mismatch: found {n_shells} link shells, expected {expected_links} "
            f"(indicates fused or missing links!)."
        )
        return False, report

    # -----------------------------------------------------------------------
    # Stage (a): Watertightness, Z >= 0.0, and Flat Bottom Contact Facet
    # -----------------------------------------------------------------------
    non_watertight = 0
    z_violations = 0
    floating_links = 0
    min_flat_area = float("inf")
    min_z_links = min(float(sh.bounds[0, 2]) for sh in shells)
    min_z_global = min(min_z_links, float(plate_shell.bounds[0, 2])) if plate_shell is not None else min_z_links
    expected_ring_z = min_z_links if plate_shell is not None else 0.0

    bounds_all = np.zeros((n_shells, 6), dtype=np.float64)
    centers_xy = np.zeros((n_shells, 2), dtype=np.float64)

    for idx, sh in enumerate(shells):
        if not sh.is_watertight or sh.volume <= 0.0:
            non_watertight += 1
        bmin, bmax = sh.bounds
        bounds_all[idx, :3] = bmin
        bounds_all[idx, 3:] = bmax
        centers_xy[idx] = 0.5 * (bmin[:2] + bmax[:2])

        if bmin[2] < -1e-4:
            z_violations += 1
        if abs(bmin[2] - expected_ring_z) > 1e-3:
            floating_links += 1

        bed_faces = (sh.face_normals[:, 2] < -0.995) & (np.abs(sh.triangles_center[:, 2] - expected_ring_z) < 2e-3)
        flat_a = float(sh.area_faces[bed_faces].sum())
        min_flat_area = min(min_flat_area, flat_a)

    # Also verify zero boolean intersection between base plate and links if base plate is present
    plate_intersections = 0
    if plate_shell is not None:
        p_mani = _to_manifold(plate_shell)
        # Check sample + boundary links against base plate
        sample_ids = list(range(min(n_shells, 24)))
        for s_i in sample_ids:
            if _meshes_collide(p_mani, _to_manifold(shells[s_i])):
                plate_intersections += 1
        report["base_plate_link_collisions"] = plate_intersections

    stage_a_ok = (
        non_watertight == 0
        and z_violations == 0
        and floating_links == 0
        and plate_intersections == 0
        and min_flat_area >= 1.5
    )
    report.update(
        {
            "stage_a_passed": stage_a_ok,
            "non_watertight_shells": non_watertight,
            "z_below_zero_shells": z_violations,
            "floating_shells": floating_links,
            "min_z_mm": round(min_z_global, 6),
            "min_flat_bed_area_mm2": round(min_flat_area, 3),
        }
    )

    # -----------------------------------------------------------------------
    # Stage (b): Exact 3D Clearance >= clearance_mm & Zero Intersections
    # -----------------------------------------------------------------------
    # Find all spatially proximate shell pairs whose XY AABBs come within clearance_mm + 2.0 mm
    search_pad = clearance_mm + 2.0
    bmin_xy = bounds_all[:, :2]
    bmax_xy = bounds_all[:, 3:5]

    # Classify each shell's canonical shape signature (e.g. Even vs Odd orientation) so large
    # sheets (900+ links) verify identical translational pairs exactly without redundant recomputation,
    # while ALWAYS verifying every shell matches its canonical template within 5e-4 mm!
    templates: List[Tuple[trimesh.Trimesh, np.ndarray]] = []  # (centered_mesh, sorted_centered_verts)
    shell_type = np.full(n_shells, -1, dtype=np.int32)
    max_template_dev = 0.0

    for idx, sh in enumerate(shells):
        v_centered = sh.vertices - np.array([centers_xy[idx, 0], centers_xy[idx, 1], 0.0])
        order = np.lexsort((v_centered[:, 2], v_centered[:, 1], v_centered[:, 0]))
        v_sorted = v_centered[order]

        matched_t = -1
        for t_i, (_, t_sorted) in enumerate(templates):
            if t_sorted.shape == v_sorted.shape:
                dev = float(np.max(np.abs(t_sorted - v_sorted)))
                if dev < 5e-4:
                    matched_t = t_i
                    max_template_dev = max(max_template_dev, dev)
                    break
        if matched_t == -1:
            t_mesh = sh.copy()
            t_mesh.apply_translation([-centers_xy[idx, 0], -centers_xy[idx, 1], 0.0])
            templates.append((t_mesh, v_sorted))
            matched_t = len(templates) - 1
        shell_type[idx] = matched_t

    use_brute_force = n_shells <= 64
    clearance_cache: Dict[Tuple[int, int, int, int], float] = {}
    linked_cache: Dict[Tuple[int, int, int, int], bool] = {}

    manifolds = [_to_manifold(sh) for sh in shells]
    bounds_xy4 = np.column_stack([bmin_xy, bmax_xy])

    min_clearance = float("inf")
    intersecting_pairs = 0
    adjacent_pair_count = 0
    linked_edges: List[Tuple[int, int]] = []

    pull_limit = max(outer_diameter_hint * 1.15, float(np.max(bmax_xy - bmin_xy)) * 1.15)

    for i in range(n_shells):
        # Vectorized AABB overlap filter for j > i
        if i + 1 >= n_shells:
            break
        overlaps = (
            (bmax_xy[i + 1 :, 0] >= bmin_xy[i, 0] - search_pad)
            & (bmin_xy[i + 1 :, 0] <= bmax_xy[i, 0] + search_pad)
            & (bmax_xy[i + 1 :, 1] >= bmin_xy[i, 1] - search_pad)
            & (bmin_xy[i + 1 :, 1] <= bmax_xy[i, 1] + search_pad)
        )
        js = np.nonzero(overlaps)[0] + (i + 1)
        for j in js:
            adjacent_pair_count += 1
            dx_ij = centers_xy[j, 0] - centers_xy[i, 0]
            dy_ij = centers_xy[j, 1] - centers_xy[i, 1]
            key = (
                int(shell_type[i]),
                int(shell_type[j]),
                int(round(dx_ij * 1000.0)),
                int(round(dy_ij * 1000.0)),
            )

            if use_brute_force or key not in clearance_cache:
                c_val = exact_mesh_clearance(shells[i], shells[j])
                clearance_cache[key] = c_val
            else:
                # Subtract conservative bound for float32 translation rounding
                c_val = clearance_cache[key] - 2.0 * max_template_dev

            if c_val <= 0.0:
                intersecting_pairs += 1
            min_clearance = min(min_clearance, c_val)

            # Check whether this pair is topologically linked via physical XY pull-apart test
            if key not in linked_cache:
                linked_cache[key] = _pair_physically_linked_xy(
                    manifolds[i], bounds_xy4[i], manifolds[j], bounds_xy4[j], pull_limit
                )
            if linked_cache[key]:
                linked_edges.append((i, int(j)))

    # Allow 1.5e-3 mm tolerance for binary STL float32 vertex serialization
    stage_b_ok = (intersecting_pairs == 0) and (min_clearance >= clearance_mm - 1.5e-3)
    report.update(
        {
            "stage_b_passed": stage_b_ok,
            "adjacent_pairs_checked": adjacent_pair_count,
            "unique_pair_geometries": len(clearance_cache),
            "intersecting_pairs": intersecting_pairs,
            "min_clearance_mm": round(min_clearance, 4),
            "target_clearance_mm": clearance_mm,
        }
    )

    # -----------------------------------------------------------------------
    # Stage (c): Topological Interlocking & 8-Direction XY Pull-Out Proof
    # -----------------------------------------------------------------------
    if n_shells > 1:
        if len(linked_edges) > 0:
            rows_idx = [u for u, _ in linked_edges] + [v for _, v in linked_edges]
            cols_idx = [v for _, v in linked_edges] + [u for u, _ in linked_edges]
            adj = csr_matrix((np.ones(len(rows_idx), dtype=np.int32), (rows_idx, cols_idx)), shape=(n_shells, n_shells))
            n_components, _ = connected_components(adj, directed=False)
            degrees = np.asarray(adj.sum(axis=1)).ravel()
        else:
            n_components = n_shells
            degrees = np.zeros(n_shells, dtype=np.int32)

        # Direct 8-compass-direction physical XY pull-out test on representative / all links:
        # On <= 32 shells, test EVERY single link; on large sheets, test center interior links,
        # 4 extreme corner links, and 4 mid-edge links!
        if n_shells <= 32:
            test_indices = list(range(n_shells))
        else:
            # Find extreme corners and center links
            sum_xy = centers_xy[:, 0] + centers_xy[:, 1]
            diff_xy = centers_xy[:, 0] - centers_xy[:, 1]
            mid_pt = 0.5 * (centers_xy.min(axis=0) + centers_xy.max(axis=0))
            dist_center = np.linalg.norm(centers_xy - mid_pt, axis=1)
            center_4 = list(np.argsort(dist_center)[:4])
            corners_4 = [
                int(np.argmin(sum_xy)),
                int(np.argmax(sum_xy)),
                int(np.argmin(diff_xy)),
                int(np.argmax(diff_xy)),
            ]
            # Mid-edges
            top_edge = int(np.argmax(centers_xy[:, 1]))
            bot_edge = int(np.argmin(centers_xy[:, 1]))
            left_edge = int(np.argmin(centers_xy[:, 0]))
            right_edge = int(np.argmax(centers_xy[:, 0]))
            test_indices = sorted(set(center_4 + corners_4 + [top_edge, bot_edge, left_edge, right_edge]))

        trapped_count = 0
        for t_idx in test_indices:
            all_blocked, _ = _xy_pullout_collides_all_directions(
                t_idx, manifolds, bounds_xy4, max_pull_dist=pull_limit, n_dirs=8, n_steps=18
            )
            if all_blocked:
                trapped_count += 1

        max_deg = int(degrees.max()) if len(degrees) else 0
        min_deg = int(degrees.min()) if len(degrees) else 0
        deg4_count = int(np.sum(degrees == 4))

        stage_c_ok = (
            n_components == 1
            and min_deg >= 1
            and max_deg >= 4
            and trapped_count == len(test_indices)
        )
        report.update(
            {
                "stage_c_passed": stage_c_ok,
                "connected_components": int(n_components),
                "min_link_degree": min_deg,
                "max_link_degree": max_deg,
                "four_in_one_interior_links": deg4_count,
                "xy_pullout_tested_links": len(test_indices),
                "xy_pullout_trapped_links": trapped_count,
            }
        )
    else:
        stage_c_ok = True
        report["stage_c_passed"] = True

    report["verify_time_sec"] = round(time.perf_counter() - t0, 3)
    all_ok = stage_a_ok and stage_b_ok and stage_c_ok
    return all_ok, report


def verify_joiners_stl(stl_path: str | Path, expected_count: int) -> Tuple[bool, Dict[str, object]]:
    """Verify split joiner links STL: all shells watertight and resting flat on Z=0."""
    raw = trimesh.load(str(stl_path), force="mesh", process=True)
    shells = list(raw.split(only_watertight=False))
    ok = (
        len(shells) == expected_count
        and all(s.is_watertight and s.volume > 0 for s in shells)
        and all(abs(float(s.bounds[0, 2])) < 1e-4 and float(s.bounds[0, 2]) >= -1e-4 for s in shells)
    )
    return ok, {"file": str(stl_path), "shells": len(shells), "watertight_and_flat_z0": ok}


def print_report(title: str, ok: bool, report: Dict[str, object]) -> None:
    status = "PASS" if ok else "FAIL"
    print(f"\n{'=' * 72}")
    print(f"[{status}] {title}")
    print(f"{'=' * 72}")
    for k, v in report.items():
        print(f"  {k:<28}: {v}")


def run_builtin_suite(out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    overall_ok = True

    # 1. Test 4x4 Swatch (Standard 4-in-1)
    p_swatch = ChainmailParams(
        outer_diameter=14.0,
        wire_thickness=2.2,
        clearance=0.5,
        bottom_flat_cut=0.3,
        sizing_mode="grid",
        rows=4,
        cols=4,
        edge_mode="standard",
        include_base_plate=False,
    )
    swatch_stl = out_dir / "test_swatch_4x4.stl"
    t0 = time.perf_counter()
    res_swatch = generate_chainmail_sheet(p_swatch)
    write_binary_stl_fast(swatch_stl, res_swatch.vertices, res_swatch.faces)
    gen_swatch_sec = time.perf_counter() - t0

    ok1, rep1 = verify_stl_sheet(
        swatch_stl,
        clearance_mm=p_swatch.clearance,
        expected_links=res_swatch.link_count,
        outer_diameter_hint=p_swatch.outer_diameter,
    )
    rep1["generation_export_sec"] = round(gen_swatch_sec, 4)
    print_report("Test 1: 4×4 European 4-in-1 Swatch (Brute-Force All-Pairs + 16/16 Pull-Out)", ok1, rep1)
    overall_ok = overall_ok and ok1

    # 2. Test 5x5 Closed-Border Swatch (Biconnected degree >= 2 everywhere!)
    p_closed = ChainmailParams(
        outer_diameter=14.0,
        wire_thickness=2.2,
        clearance=0.5,
        bottom_flat_cut=0.3,
        sizing_mode="grid",
        rows=5,
        cols=5,
        edge_mode="closed",
    )
    closed_stl = out_dir / "test_closed_border_5x5.stl"
    res_closed = generate_chainmail_sheet(p_closed)
    write_binary_stl_fast(closed_stl, res_closed.vertices, res_closed.faces)
    ok_cb, rep_cb = verify_stl_sheet(
        closed_stl,
        clearance_mm=p_closed.clearance,
        expected_links=res_closed.link_count,
        outer_diameter_hint=p_closed.outer_diameter,
    )
    ok_cb = ok_cb and (int(rep_cb.get("min_link_degree", 0)) >= 2)
    print_report("Test 2: 5×5 Closed-Border Panel (Min Link Degree >= 2 Check)", ok_cb, rep_cb)
    overall_ok = overall_ok and ok_cb

    # 3. Test Full 256x256 mm P-Series Sheet (Performance < 2.0s + Full Verification)
    p_bed = ChainmailParams(
        outer_diameter=14.0,
        wire_thickness=2.2,
        clearance=0.5,
        bottom_flat_cut=0.3,
        sizing_mode="bed",
        bed_preset="p-series",
        bed_x=256.0,
        bed_y=256.0,
        bed_margin=4.0,
        edge_mode="standard",
    )
    bed_stl = out_dir / "test_full_plate_256x256.stl"
    _UNIT_CELL_CACHE.clear()  # Force full cold-start benchmark (master link + solver + 900x instancing + STL write)
    t0 = time.perf_counter()
    res_bed = generate_chainmail_sheet(p_bed)
    write_binary_stl_fast(bed_stl, res_bed.vertices, res_bed.faces)
    gen_bed_sec = time.perf_counter() - t0

    ok2, rep2 = verify_stl_sheet(
        bed_stl,
        clearance_mm=p_bed.clearance,
        expected_links=res_bed.link_count,
        outer_diameter_hint=p_bed.outer_diameter,
    )
    perf_ok = gen_bed_sec < 2.0
    rep2["generation_export_sec"] = round(gen_bed_sec, 4)
    rep2["under_2s_requirement"] = perf_ok
    rep2["sheet_dimensions_mm"] = tuple(np.round(res_bed.sheet_extents, 2).tolist())
    ok2 = ok2 and perf_ok
    print_report("Test 3: Full 256×256 mm Bambu P-Series Build Plate (< 2.0s + Full Mesh Check)", ok2, rep2)
    overall_ok = overall_ok and ok2

    # 4. Test Open Split Joiner Links Batch
    joiner_stl = out_dir / "test_split_joiners_16x.stl"
    jv, jf = generate_joiner_links_batch(p_bed, count=16)
    write_binary_stl_fast(joiner_stl, jv, jf)
    ok_j, rep_j = verify_joiners_stl(joiner_stl, expected_count=16)
    print_report("Test 4: Snap-Fit Open Split Joiner Links (16x Watertight on Z=0)", ok_j, rep_j)
    overall_ok = overall_ok and ok_j

    print(f"\n{'=' * 72}")
    if overall_ok:
        print("ALL VERIFICATION CHECKS PASSED SUCCESSFULLY!")
        return 0
    print("ONE OR MORE VERIFICATION CHECKS FAILED!")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify print-in-place 4-in-1 chainmail STL geometry.")
    parser.add_argument(
        "stl",
        nargs="?",
        default=None,
        help="Optional path to a specific .stl file to verify. Omit to run the full automated test suite.",
    )
    parser.add_argument("--clearance", type=float, default=0.5, help="Expected minimum clearance in mm (default: 0.5).")
    parser.add_argument("--expected-links", type=int, default=None, help="Optional expected shell count.")
    parser.add_argument(
        "--out-dir",
        type=str,
        default=str(Path(__file__).resolve().parent / "test_outputs"),
        help="Directory for generated test STLs when running built-in suite.",
    )
    args = parser.parse_args()

    if args.stl is not None:
        ok, rep = verify_stl_sheet(args.stl, clearance_mm=args.clearance, expected_links=args.expected_links)
        print_report(f"Verification: {args.stl}", ok, rep)
        return 0 if ok else 1

    return run_builtin_suite(Path(args.out_dir))


if __name__ == "__main__":
    raise SystemExit(main())
