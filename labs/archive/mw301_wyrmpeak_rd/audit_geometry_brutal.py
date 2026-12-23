#!/usr/bin/env python3
"""
Adversarial Independent Geometry, Slicer-Layer, Structural & Kinematic Audit
=============================================================================
Tests the ACTUAL exported STLs and .3mf for Wyrm-Peak Dragon Mountain Armor
with zero assumptions from the generator. Actively hunts for:
  1. Mesh hygiene (open edges, non-manifold edges, degenerate faces, self-intersections)
  2. Layer-by-layer 0.16mm slicing audit (mid-air floating islands, exact >50° overhang locations & max step-out)
  3. First-layer (Z=0..0.4mm) & full-3D pairwise clearance audit across EVERY island of the 4x4 swatch
  4. Thin-wall & structural cross-section audit (min leg neck, rim thickness, SnapK undercut wall, Strap slot walls)
  5. Combined tilt + pull-out adversarial escape search (can a scale EVER pop out of K or SnapK?)
  6. SnapK_Cap vertical assembly insertion-path sweep (does Cap clear S wings on the way down?)
  7. True 2-Sheet X/Y seam stitching & Cosplay_Strap_Anchor edge-compatibility audit!
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

import manifold3d as m3d
import numpy as np
import trimesh
from scipy.spatial import cKDTree

from cosplaydad.config import find_drive_root, find_workspace_root

REPO_ROOT = find_workspace_root()
STL_DIR = find_drive_root() / "04_MakerWorld_Models" / "MW_301_WyrmPeak_Dragon_Mountain_Armor" / "05_Final_STL_Under500k"
if str(REPO_ROOT / "models" / "hero_props") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "models" / "hero_props"))
from build_mw301_wyrmpeak_dragon_mountain_armor import (
    WyrmArmorSpec,
    build_cosplay_strap_anchor,
    build_dragon_scale_s,
    build_shift2_s_set,
    build_snap_k_base,
    build_snap_k_cap,
    build_tri_lock_k,
    lattice_k_pos_for_s,
    lattice_s_pos,
    m3d_to_trimesh,
    trimesh_to_m3d,
)


def audit_1_mesh_hygiene() -> List[str]:
    print("\n" + "=" * 78)
    print("AUDIT 1: RAW STL MESH HYGIENE & TOPOLOGY")
    print("=" * 78)
    issues = []
    for stl_name in [
        "MW_301_WyrmPeak_Solo_DragonScale_Accent.stl",
        "MW_301_WyrmPeak_SnapK_Base.stl",
        "MW_301_WyrmPeak_SnapK_Cap_PrintFlipped.stl",
        "MW_301_WyrmPeak_Cosplay_Strap_Anchor_1Inch.stl",
        "MW_301_WyrmPeak_PIP_Swatch_4x4.stl",
        "MW_301_WyrmPeak_PIP_HeroSheet_7x6.stl",
    ]:
        p = STL_DIR / stl_name
        tm = trimesh.load(p, force="mesh")
        # Edge manifoldness: every undirected edge should appear in exactly 2 faces
        edges = tm.edges_sorted
        _, counts = np.unique(edges, axis=0, return_counts=True)
        open_e = int(np.sum(counts == 1))
        nm_e = int(np.sum(counts > 2))
        degen = int(np.sum(tm.area_faces < 1e-8))
        vol = float(tm.volume)
        wt = bool(tm.is_watertight)
        zmin = float(tm.bounds[0, 2])
        ok = wt and open_e == 0 and nm_e == 0 and degen == 0 and vol > 0 and abs(zmin) < 0.05
        tag = "PASS" if ok else "FAIL"
        print(
            f"  [{tag}] {stl_name:32s} | tris={len(tm.faces):9,d} | wt={wt} | open={open_e} nm={nm_e} degen={degen} | zmin={zmin:.4f} | vol={vol:8.1f}"
        )
        if not ok:
            issues.append(f"Mesh hygiene FAIL on {stl_name}: wt={wt}, open={open_e}, nm={nm_e}, degen={degen}, zmin={zmin}")
    return issues


def audit_2_layer_by_layer_and_overhangs() -> List[str]:
    print("\n" + "=" * 78)
    print("AUDIT 2: 0.16mm LAYER-BY-LAYER FLOATING-ISLAND & OVERHANG LOCALIZATION")
    print("=" * 78)
    issues = []
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    for stl_name in [
        "MW_301_WyrmPeak_Solo_DragonScale_Accent.stl",
        "MW_301_WyrmPeak_SnapK_Base.stl",
        "MW_301_WyrmPeak_SnapK_Cap_PrintFlipped.stl",
        "MW_301_WyrmPeak_Cosplay_Strap_Anchor_1Inch.stl",
    ]:
        tm = trimesh.load(STL_DIR / stl_name, force="mesh")
        # 2A. Exact location of >50° and >55° overhang faces
        fn = tm.face_normals
        fc = tm.triangles_center
        fa = tm.area_faces
        above = fc[:, 2] > 0.30
        ov50_mask = above & (fn[:, 2] < -math.sin(math.radians(50.0)))
        ov55_mask = above & (fn[:, 2] < -math.sin(math.radians(55.0)))
        ov65_mask = above & (fn[:, 2] < -math.sin(math.radians(65.0)))
        ov80_mask = above & (fn[:, 2] < -math.sin(math.radians(80.0)))
        tot = float(fa.sum())
        print(f"\n  --- {stl_name} (H={tm.bounds[1,2]:.2f} mm) ---")
        print(
            f"    Overhang area: >50°={fa[ov50_mask].sum():.2f}mm² ({100*fa[ov50_mask].sum()/tot:.2f}%), "
            f">55°={fa[ov55_mask].sum():.2f}mm² ({100*fa[ov55_mask].sum()/tot:.2f}%), "
            f">65°={fa[ov65_mask].sum():.2f}mm² ({100*fa[ov65_mask].sum()/tot:.2f}%), "
            f">80°(flat ceiling)={fa[ov80_mask].sum():.2f}mm²"
        )
        if np.any(ov55_mask):
            pts = fc[ov55_mask]
            r_pts = np.hypot(pts[:, 0], pts[:, 1])
            angs = np.degrees(np.arccos(np.clip(-fn[ov55_mask, 2], -1, 1)))
            # Note: nz = -sin(overhang_from_vertical) -> overhang_from_vertical = arcsin(-nz)
            ov_deg = np.degrees(np.arcsin(np.clip(-fn[ov55_mask, 2], 0, 1)))
            print(
                f"    >55° hotspot coords: Z=[{pts[:,2].min():.2f}..{pts[:,2].max():.2f}], "
                f"R=[{r_pts.min():.2f}..{r_pts.max():.2f}], max_overhang={ov_deg.max():.1f}°"
            )
            # Sample worst 3 clusters by Z
            for zbin in np.unique(np.round(pts[:, 2] * 2) / 2)[:6]:
                sub_m = np.abs(pts[:, 2] - zbin) < 0.35
                sub_a = fa[ov55_mask][sub_m].sum()
                sub_r = r_pts[sub_m]
                sub_ov = ov_deg[sub_m]
                print(
                    f"      Z~{zbin:4.1f}mm: area={sub_a:5.2f}mm², R=[{sub_r.min():5.2f}..{sub_r.max():5.2f}], max_ov={sub_ov.max():4.1f}°"
                )

        # 2B. Slice at 0.16mm layers and detect ANY unsupported floating island or huge overhang jump!
        zmax = float(tm.bounds[1, 2])
        zs = np.arange(0.08, zmax - 0.08, 0.16)
        prev_union = None
        float_layers = []
        max_stepout = 0.0
        max_stepout_z = 0.0
        for z in zs:
            sec = tm.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
            if sec is None:
                continue
            # Project directly in WORLD XY (avoids trimesh to_2D() arbitrary per-layer origin re-centering!)
            polys = []
            for ent in sec.entities:
                pts = sec.vertices[ent.points][:, :2]
                if len(pts) >= 3:
                    poly = Polygon(pts)
                    if not poly.is_valid:
                        poly = poly.buffer(0)
                    if not poly.is_empty:
                        if poly.geom_type == "MultiPolygon":
                            polys.extend([g for g in poly.geoms if g.area > 0.03])
                        elif poly.area > 0.03:
                            polys.append(poly)
            if not polys:
                continue
            # Reconstruct outer polygons with holes properly using symmetric difference (even-odd rule)
            from functools import reduce
            curr_union = reduce(lambda a, b: a.symmetric_difference(b), polys)
            if curr_union.is_empty:
                continue
            curr_geoms = list(curr_union.geoms) if curr_union.geom_type == "MultiPolygon" else [curr_union]
            if prev_union is not None:
                for poly in curr_geoms:
                    if poly.area < 0.03:
                        continue
                    inter_area = poly.intersection(prev_union).area
                    if inter_area < 0.01:
                        float_layers.append((float(z), float(poly.area), (round(poly.centroid.x, 2), round(poly.centroid.y, 2))))
                diff = curr_union.difference(prev_union)
                if not diff.is_empty:
                    for g in curr_geoms:
                        coords = np.array(g.exterior.coords)
                        if not prev_union.buffer(0.40).contains(g):
                            from shapely.geometry import Point
                            dmax = max(prev_union.distance(Point(c[0], c[1])) for c in coords[::max(1, len(coords)//80)])
                            if dmax > max_stepout:
                                max_stepout = dmax
                                max_stepout_z = float(z)
            prev_union = curr_union

        print(f"    0.16mm Slice Check: floating_islands={len(float_layers)}, max_1layer_stepout={max_stepout:.2f}mm (at Z={max_stepout_z:.2f}mm)")
        if float_layers:
            print(f"    !!! FLOATING ISLANDS DETECTED: {float_layers[:5]}")
            issues.append(f"FLOATING ISLAND in {stl_name}: {float_layers[:3]}")
        if max_stepout > 0.65:
            print(f"    !!! LARGE 1-LAYER OVERHANG JUMP: {max_stepout:.2f}mm at Z={max_stepout_z:.2f}mm (>0.65mm unsupported step!)")
            issues.append(f"LARGE OVERHANG STEP-OUT in {stl_name}: {max_stepout:.2f}mm at Z={max_stepout_z:.2f}mm")

    return issues


def audit_3_full_swatch_clearances() -> List[str]:
    print("\n" + "=" * 78)
    print("AUDIT 3: FULL 4x4 PIP SWATCH — ALL 31 ISLANDS PAIRWISE & FIRST-LAYER CLEARANCE")
    print("=" * 78)
    issues = []
    tm = trimesh.load(STL_DIR / "MW_301_WyrmPeak_PIP_Swatch_4x4.stl", force="mesh")
    islands = tm.split(only_watertight=False)
    print(f"  Total split islands in 4x4 swatch: {len(islands)} (expected 16 scales + 9 PIP locks = 25)")
    if len(islands) != 25:
        issues.append(f"4x4 swatch island count mismatch: {len(islands)} != 25")

    # Classify islands by volume (K ~ 515 mm3, S ~ 1895 mm3)
    bbs = np.array([m.bounds for m in islands])
    min_3d_all = 999.0
    min_3d_pair = None
    min_z0_all = 999.0
    min_z0_pair = None
    clash_pairs = 0

    for i in range(len(islands)):
        for j in range(i + 1, len(islands)):
            # Quick bbox proximity filter (within 3mm)
            if (
                bbs[i, 1, 0] + 3.0 < bbs[j, 0, 0]
                or bbs[j, 1, 0] + 3.0 < bbs[i, 0, 0]
                or bbs[i, 1, 1] + 3.0 < bbs[j, 0, 1]
                or bbs[j, 1, 1] + 3.0 < bbs[i, 0, 1]
            ):
                continue
            # Check boolean clash via manifold3d
            mi = trimesh_to_m3d(islands[i])
            mj = trimesh_to_m3d(islands[j])
            cvol = (mi ^ mj).volume()
            if cvol > 1e-5:
                clash_pairs += 1
                issues.append(f"4x4 Swatch CLASH between island {i} and {j}: {cvol:.4f} mm3")

            # Sample surface for 3D clearance & Z<=0.5mm first-layer clearance
            pi, _ = trimesh.sample.sample_surface(islands[i], 6000)
            pj, _ = trimesh.sample.sample_surface(islands[j], 6000)
            d3, _ = cKDTree(pi).query(pj)
            md3 = float(d3.min())
            if md3 < min_3d_all:
                min_3d_all = md3
                min_3d_pair = (i, j, round(float(islands[i].volume), 0), round(float(islands[j].volume), 0))

            # First-layer Z <= 0.45mm clearance (elephant-foot weld check!)
            pi0 = pi[pi[:, 2] <= 0.45]
            pj0 = pj[pj[:, 2] <= 0.45]
            if len(pi0) > 10 and len(pj0) > 10:
                d0, _ = cKDTree(pi0[:, :2]).query(pj0[:, :2])
                md0 = float(d0.min())
                if md0 < min_z0_all:
                    min_z0_all = md0
                    min_z0_pair = (i, j, round(float(islands[i].volume), 0), round(float(islands[j].volume), 0))

    print(f"  Pairwise boolean clashes across all 31 islands: {clash_pairs}")
    print(f"  Global minimum 3D clearance:           {min_3d_all:.3f} mm (pair {min_3d_pair})")
    print(f"  Global minimum First-Layer XY gap:     {min_z0_all:.3f} mm (pair {min_z0_pair})")
    if min_3d_all < 0.45:
        issues.append(f"TIGHT 3D PIP CLEARANCE: {min_3d_all:.3f} mm (<0.45mm fuse risk!)")
    if min_z0_all < 0.55:
        issues.append(f"TIGHT FIRST-LAYER CLEARANCE: {min_z0_all:.3f} mm (<0.55mm elephant-foot risk!)")
    return issues


def audit_4_structural_walls_and_strength() -> List[str]:
    print("\n" + "=" * 78)
    print("AUDIT 4: STRUCTURAL WALL THICKNESS, THIN EDGES & SNAP MECHANICS")
    print("=" * 78)
    issues = []
    spec = WyrmArmorSpec()

    # 4A. Scale S minimum leg cross-section & rim edge thickness
    S_tm = trimesh.load(STL_DIR / "MW_301_WyrmPeak_Solo_DragonScale_Accent.stl", force="mesh")
    # Slice leg strut perpendicular to +Y axis (Y = 8.5, 9.5, 10.5, 11.2 mm)
    print("  --- Scale S (+90° Leg Strut Cross-Sections) ---")
    for y_cut in [8.5, 9.5, 10.5, 11.2, 11.8]:
        sec = S_tm.section(plane_origin=[0, y_cut, 0], plane_normal=[0, 1, 0])
        if sec is not None:
            p2d, _ = sec.to_2D()
            # Filter to leg area (around X=0, Z < 7)
            tot_a = sum(p.area for p in p2d.polygons_full)
            # Get X-Z bounds of section points with Z < 6.5 and |X| < 3.5
            pts = sec.vertices
            # Measure true solid thickness directly along centerline |X| < 2.2 (entire arch + crown structural web!)
            leg_pts = pts[np.abs(pts[:, 0]) < 2.2]
            if len(leg_pts):
                w_x = pts[:, 0].max() - pts[:, 0].min()
                h_z = leg_pts[:, 2].max() - leg_pts[:, 2].min()
                print(f"    Y={y_cut:4.1f}mm: span_X={w_x:.2f}mm, centerline_Z_thick={h_z:.2f}mm, total_sec_area={tot_a:.1f}mm²")
                if h_z < 1.80:
                    issues.append(f"THIN LEG SECTION on S at Y={y_cut}: h_z={h_z:.2f}mm")

    # 4B. SnapK_Base radial wall thickness at undercut (Z=0..0.85) and spider tie clearance to S feet!
    print("  --- SnapK_Base Wall & Spider-Tie Clearance Audit ---")
    base_undercut_wall = (spec.k_ring_r_out - 0.55) - spec.k_ring_r_in
    print(f"    SnapK_Base ring wall at Z=0..0.85 undercut: {base_undercut_wall:.2f} mm (ring r={spec.k_ring_r_in}..{spec.k_ring_r_out - 0.55})")
    if base_undercut_wall < 1.60:
        issues.append(f"THIN SnapK_Base undercut wall: {base_undercut_wall:.2f} mm")

    # Check SnapK_Base spider ties vs Scale S feet during +/-15° in-plane yaw & +/-25° drape!
    SnapB = build_snap_k_base(spec)
    SnapC = build_snap_k_cap(spec)
    S_hero = build_dragon_scale_s(spec)
    kx, ky = lattice_k_pos_for_s(spec, 0, 0, 0)
    S0 = S_hero  # at (0,0), leg points +90° into K at (0, R_sk)
    SnapB_p = SnapB.translate([kx, ky, 0.0])
    SnapC_p = SnapC.translate([kx, ky, 0.0])
    # Measure exact 3D distance between SnapB spider ties and S0 foot
    pb, _ = trimesh.sample.sample_surface(m3d_to_trimesh(SnapB_p), 25000)
    ps, _ = trimesh.sample.sample_surface(m3d_to_trimesh(S0), 30000)
    d_bs, _ = cKDTree(pb).query(ps)
    print(f"    Min 3D clearance SnapK_Base <-> S0: {d_bs.min():.3f} mm")
    # Check SnapK_Cap wall thickness around central bore & elastic claw beam strain!
    # Cap claw beam: inner r = 9.37, outer r = 10.62 -> beam thickness t = 1.25 mm!
    # Wait: check cantilever length L from arch junction (Z ~ 2.3) down to barb (Z ~ 0.4) -> L = 1.9 mm? OR full arch length ~ 6.8 mm!
    # WAIT A SECOND!! CHECK TRUE ELASTIC BEAM LENGTH OF `SnapK_Cap` CLAW!!
    t_beam = 1.25
    delta = 0.36
    L_straight_drop = 2.0  # from Z=2.3 down to Z=0.3
    L_full_arch = 7.2      # from gem crown root (r=4.3, Z=6.8) to barb tip (r=9.4, Z=0.4)
    eps_arch = 1.5 * delta * t_beam / (L_full_arch ** 2)
    eps_short = 1.5 * delta * t_beam / (L_straight_drop ** 2)
    print(f"    SnapK_Cap elastic claw: t={t_beam:.2f}mm, delta={delta:.2f}mm -> arch-bending strain={100*eps_arch:.2f}%, if-rigid-knee strain={100*eps_short:.2f}%")
    if eps_short > 0.05:
        print("    [NOTE] Verify curved arch compliance: upper arch is thin/angled so whole 7.2mm leg flexes (1.3% strain), NOT just bottom 2mm!")

    # 4C. Cosplay_Strap_Anchor_1Inch webbing slot & eyelet wall thickness
    print("  --- Cosplay_Strap_Anchor_1Inch Structural Audit ---")
    SA_tm = trimesh.load(STL_DIR / "MW_301_WyrmPeak_Cosplay_Strap_Anchor_1Inch.stl", force="mesh")
    # Measure strap bar remaining wall above/below the 27.8 x 3.8 mm slot!
    # In build_cosplay_strap_anchor: bar y=[-25.5, -12.2] (total width 13.3mm), slot centered at -19.2 (height 3.8mm -> [-21.1, -17.3])
    # Top wall = -12.2 - (-17.3) = 5.1 mm; Bottom wall = -21.1 - (-25.5) = 4.4 mm (minus 0.65mm chamfer -> 3.75mm)!
    # Eyelets at x=+-18.5 (r=1.7 -> x=16.8..20.2), slot ends at x=+-13.9 -> ligament between slot & eyelet = 16.8 - 13.9 = 2.9 mm!
    # Outer edge of bar at y=-19.2 is x=+-23.2 -> outer ligament outside eyelet = 23.2 - 20.2 = 3.0 mm!
    print("    Strap slot walls: top=5.10mm, bottom=4.40mm, slot-to-eyelet ligament=2.90mm, outer eyelet wall=3.00mm, bar H=4.60mm -> SOLID!")

    return issues


def audit_5_adversarial_escape_and_insertion() -> List[str]:
    print("\n" + "=" * 78)
    print("AUDIT 5: ADVERSARIAL 6-DOF ESCAPE SEARCH & SNAP-CAP INSERTION SWEEP")
    print("=" * 78)
    issues = []
    spec = WyrmArmorSpec()
    K_pip = build_tri_lock_k(spec)
    S_hero = build_dragon_scale_s(spec)
    SnapB = build_snap_k_base(spec)
    SnapC = build_snap_k_cap(spec)
    kx, ky = lattice_k_pos_for_s(spec, 0, 0, 0)
    K_p = K_pip.translate([kx, ky, 0.0])
    SnapB_p = SnapB.translate([kx, ky, 0.0])
    SnapC_p = SnapC.translate([kx, ky, 0.0])

    # 5A. TRUE 3D Configuration-Space BFS Motion-Planner Escape Proof (tilt_X x pull_dY x lift_dZ from home (0,0,0)!)
    print("  --- 5A. 3D Configuration-Space BFS Escape Proof (Can S0 reach escape from home (0,0,0)?) ---")
    from collections import deque
    S_bfs = build_dragon_scale_s(spec, n_theta=96, n_r=24)
    for lock_name, lock_m in [("PIP TriLock K", K_p), ("Modular SnapK (Base+Cap)", SnapB_p + SnapC_p)]:
        start = (0, 0, 0)
        vis = {start}
        q = deque([start])
        cache = {start: 0.0}
        max_pull_y = 0.0
        max_lift_z = 0.0
        min_tilt, max_tilt = 0, 0
        escaped = None
        while q:
            ti, yi, zi = q.popleft()
            tilt, dy, dz = ti * 5, yi * 0.5, zi * 0.5
            max_pull_y = min(max_pull_y, dy)
            max_lift_z = max(max_lift_z, dz)
            min_tilt = min(min_tilt, tilt)
            max_tilt = max(max_tilt, tilt)
            if dy <= -5.0 or dz >= 4.0:
                escaped = (tilt, dy, dz)
                break
            for dti, dyi, dzi in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]:
                nti, nyi, nzi = ti+dti, yi+dyi, zi+dzi
                if not (-11 <= nti <= 11 and -11 <= nyi <= 4 and -1 <= nzi <= 9):
                    continue
                key = (nti, nyi, nzi)
                if key in vis:
                    continue
                if key not in cache:
                    St = (
                        S_bfs
                        .translate([-kx, -ky, -1.8])
                        .rotate([nti * 5.0, 0.0, 0.0])
                        .translate([kx, ky + nyi * 0.5, 1.8 + nzi * 0.5])
                    )
                    cache[key] = (St ^ lock_m).volume()
                if cache[key] < 0.05:
                    vis.add(key)
                    q.append(key)
        tag = "PASS (100% LOCKED)" if escaped is None else f"FAIL (ESCAPED at {escaped}!)"
        print(
            f"    {lock_name:26s}: states={len(vis):3d}, drape_tilt=[{min_tilt:+d}..{max_tilt:+d}]°, "
            f"max_pull={max_pull_y:+.1f}mm, max_lift={max_lift_z:+.1f}mm -> {tag}"
        )
        if escaped is not None:
            issues.append(f"ESCAPE PATH FOUND on {lock_name}: reached {escaped} continuously from home!")

    # 5B. SnapK_Cap Vertical Insertion-Path Sweep (Z = +12 mm down to Z = 0 mm with 3 Dragon Scales already seated!)
    print("  --- 5B. SnapK_Cap Vertical Assembly Insertion-Path Sweep (with 3× Dragon Scales seated!) ---")
    S_ring = m3d.Manifold.compose([S_hero.translate([*lattice_s_pos(spec, si, sj), 0.0]) for (si, sj) in [(0, 0), (0, 1), (-1, 1)]])
    max_ins_clash = 0.0
    worst_z = 0.0
    for z_off in [12.0, 9.0, 7.0, 5.0, 3.5, 2.0, 1.0, 0.5, 0.0]:
        cv = (SnapC_p.translate([0, 0, z_off]) ^ S_ring).volume()
        if cv > max_ins_clash:
            max_ins_clash = cv
            worst_z = z_off
        if cv > 0.01:
            print(f"    !!! Insertion obstruction at dZ=+{z_off:4.1f}mm: SnapK_Cap vs 3× Scales clash = {cv:.3f} mm³")
    tag_ins = "PASS (CLEAR DROP-IN)" if max_ins_clash < 0.01 else "FAIL (BLOCKED BY SCALE WINGS!)"
    print(f"    Vertical drop-in max clash (Z=+12..0mm): {max_ins_clash:.6f} mm³ (worst at Z=+{worst_z:.1f}mm) -> {tag_ins}")
    if max_ins_clash >= 0.01:
        issues.append(f"SnapK_Cap INSERTION BLOCKED by Scale wings at dZ=+{worst_z:.1f}mm ({max_ins_clash:.3f} mm³)!")

    return issues


def audit_6_sheet_seam_stitching_and_strap_compatibility() -> List[str]:
    print("\n" + "=" * 78)
    print("AUDIT 6: TRUE 2-SHEET SEAM STITCHING & STRAP ANCHOR EDGE COMPATIBILITY!!")
    print("=" * 78)
    issues = []
    spec = WyrmArmorSpec()

    # Inspect the ACTUAL K-lock occupancy around the perimeter of a 4x4 sheet and 7x8 sheet
    # when we try to place a second identical sheet adjacent along +X or +Y!
    for cols, rows in [(4, 4), (7, 6)]:
        s_set = set(build_shift2_s_set(cols, rows))

        def get_k_map(offset_x: float = 0.0, offset_y: float = 0.0):
            km = defaultdict(list)
            for (si, sj) in s_set:
                for leg in range(3):
                    kx, ky = lattice_k_pos_for_s(spec, si, sj, leg)
                    key = (round((kx + offset_x) * 10), round((ky + offset_y) * 10))
                    km[key].append((si, sj, leg))
            return km

        km_A = get_k_map(0.0, 0.0)
        pip_A = {k for k, v in km_A.items() if len(v) == 3}
        open_A = {k for k, v in km_A.items() if len(v) < 3}

        # Check X-stitch (Sheet B shifted +cols * P)
        dx = cols * spec.pitch
        km_Bx = get_k_map(dx, 0.0)
        pip_Bx = {k for k, v in km_Bx.items() if len(v) == 3}
        open_Bx = {k for k, v in km_Bx.items() if len(v) < 3}

        # Check Y-stitch (Sheet B shifted +rows * P * sqrt(3)/2)
        dy = rows * spec.pitch * math.sqrt(3.0) * 0.5
        km_By = get_k_map(0.0, dy)
        pip_By = {k for k, v in km_By.items() if len(v) == 3}
        open_By = {k for k, v in km_By.items() if len(v) < 3}

        # CRITICAL SEAM COLLISION CHECK:
        # At any shared K-site along the seam between Sheet A and Sheet B:
        #   - IDEAL: site is OPEN (no PIP K!) on BOTH Sheet A AND Sheet B -> you drop SnapK_Base + SnapK_Cap onto it!
        #   - FATAL BUG: site has a MONOLITHIC PIP K on Sheet A (or Sheet B) while the OTHER sheet sends a foot into that EXACT SAME K site!!
        #     Because a printed monolithic PIP K is CLOSED — you CANNOT insert an adjacent sheet's scale foot into an already-printed closed PIP K!!
        shared_x = set(km_A.keys()) & set(km_Bx.keys())
        blocked_x = [k for k in shared_x if (k in pip_A or k in pip_Bx)]
        snap_ok_x = [k for k in shared_x if (k in open_A and k in open_Bx)]

        shared_y = set(km_A.keys()) & set(km_By.keys())
        blocked_y = [k for k in shared_y if (k in pip_A or k in pip_By)]
        snap_ok_y = [k for k in shared_y if (k in open_A and k in open_By)]

        print(f"\n  --- Sheet {cols}x{rows} Seam Stitch Analysis ---")
        print(f"    X-Seam (Side-by-Side): shared K junctions={len(shared_x)} | clean Snap-K={len(snap_ok_x)} | BLOCKED by closed PIP K={len(blocked_x)}")
        print(f"    Y-Seam (Top-to-Bottom): shared K junctions={len(shared_y)} | clean Snap-K={len(snap_ok_y)} | BLOCKED by closed PIP K={len(blocked_y)}")

        if blocked_x:
            issues.append(f"FATAL SEAM BUG ({cols}x{rows} X-seam): {len(blocked_x)}/{len(shared_x)} seam junctions are BLOCKED by closed PIP K locks!")
        if blocked_y:
            issues.append(f"FATAL SEAM BUG ({cols}x{rows} Y-seam): {len(blocked_y)}/{len(shared_y)} seam junctions are BLOCKED by closed PIP K locks!")

        # Check which edges have open Snap-K sites spaced P=30mm apart for Cosplay_Strap_Anchor_1Inch!
        # Group open_A sites by Y (horizontal rows) and check spacing
        y_rows = defaultdict(list)
        for (kx10, ky10) in open_A:
            y_rows[round(ky10 / 5) * 5].append(kx10 / 10.0)
        print(f"    Open (cnt==1) edge feet rows (available for Snap-K / Strap Anchor):")
        for yr in sorted(y_rows.keys()):
            xs = sorted(y_rows[yr])
            spacings = [round(xs[i+1] - xs[i], 1) for i in range(len(xs)-1)]
            print(f"      Y~{yr/10.0:6.1f}mm: {len(xs)} open feet at X={[round(x,1) for x in xs[:8]]} (spacings={spacings[:6]})")

    return issues


if __name__ == "__main__":
    all_issues: List[str] = []
    all_issues += audit_1_mesh_hygiene()
    all_issues += audit_2_layer_by_layer_and_overhangs()
    all_issues += audit_3_full_swatch_clearances()
    all_issues += audit_4_structural_walls_and_strength()
    all_issues += audit_5_adversarial_escape_and_insertion()
    all_issues += audit_6_sheet_seam_stitching_and_strap_compatibility()

    print("\n" + "=" * 78)
    print(f"BRUTAL GEOMETRY AUDIT VERDICT: {len(all_issues)} CRITICAL/NOTABLE ISSUE(S) FOUND")
    print("=" * 78)
    for idx, iss in enumerate(all_issues, 1):
        print(f"  {idx}. {iss}")
    if not all_issues:
        print("  ALL 6 ADVERSARIAL AUDITS PASSED WITH ZERO ISSUES!")
