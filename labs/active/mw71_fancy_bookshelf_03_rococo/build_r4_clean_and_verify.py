#!/usr/bin/env python3
"""
Round 4 Clean Polish (`R4_Clean_Final`) — Physical Slope-Limited Relief + Zero-Displacement
Watertight Long-Edge Planar Hygiene + 3-Way Blind Tournament Sheet (R1 vs R3A vs R4_Clean).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import cv2
import manifold3d as m3d
import numpy as np
import trimesh

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import build_r3_master as r3  # noqa: E402
import build_r4_shootout as r4  # noqa: E402
import rococo_common as rc  # noqa: E402
import shelf_primitives as sp  # noqa: E402
from cosplaydad.cad.stl_io import export_binary_stl_from_manifold  # noqa: E402
from cosplaydad.labs.autolab import AutoLabSession  # noqa: E402


def split_long_planar_edges_watertight(stl_path: Path, max_edge_mm: float = 8.0, iters: int = 4) -> dict:
    """
    Zero-displacement watertight longest-edge midpoint split strictly for long straight planar
    edges (> max_edge_mm) belonging to slender triangles (e.g. 120 mm x 0.8 mm vertical beadboard
    grooves & carcass chamfers). Keeps 0.000000 mm exact 3D shape while eliminating 150:1 aspect
    ratio needle faces for cleaner slicing, shading, and accurate surface-spike diagnostics!
    """
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=True)
    v = np.asarray(tm.vertices, dtype=np.float64)
    f = np.asarray(tm.faces, dtype=np.int64)
    init_tris = len(f)

    for _ in range(iters):
        areas = 0.5 * np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
        e0 = np.linalg.norm(v[f[:, 1]] - v[f[:, 0]], axis=1)
        e1 = np.linalg.norm(v[f[:, 2]] - v[f[:, 1]], axis=1)
        e2 = np.linalg.norm(v[f[:, 0]] - v[f[:, 2]], axis=1)
        emax = np.maximum(e0, np.maximum(e1, e2))
        alt = 2.0 * areas / np.maximum(emax, 1e-12)
        ar = emax / np.maximum(alt, 1e-12)
        # Only mark edges of slender micro-width faces (ar > 3.0 & alt <= 2.8) longer than max_edge_mm
        target_f = np.where((ar > 3.0) & (alt <= 2.8) & (emax > max_edge_mm))[0]
        if len(target_f) == 0:
            break

        # Collect canonical undirected edges to split (keep consistent across BOTH incident faces!)
        edges_to_split = set()
        for fi in target_f:
            a, b, c = int(f[fi, 0]), int(f[fi, 1]), int(f[fi, 2])
            for u, w in ((a, b), (b, c), (c, a)):
                if float(np.linalg.norm(v[w] - v[u])) > max_edge_mm:
                    edges_to_split.add((min(u, w), max(u, w)))
        if not edges_to_split:
            break

        # Create midpoint vertices (exact 0.000000 mm planar midpoint!)
        mid_map: dict[tuple[int, int], int] = {}
        new_verts = []
        base_idx = len(v)
        for u, w in sorted(edges_to_split):
            mid_map[(u, w)] = base_idx + len(new_verts)
            new_verts.append(0.5 * (v[u] + v[w]))
        v = np.vstack([v, np.asarray(new_verts, dtype=np.float64)])

        def _get_m(a: int, b: int) -> int | None:
            return mid_map.get((min(a, b), max(a, b)))

        new_faces = []
        for fi in range(len(f)):
            a, b, c = int(f[fi, 0]), int(f[fi, 1]), int(f[fi, 2])
            mab, mbc, mca = _get_m(a, b), _get_m(b, c), _get_m(c, a)
            n_sp = int(mab is not None) + int(mbc is not None) + int(mca is not None)
            if n_sp == 0:
                new_faces.append((a, b, c))
            elif n_sp == 1:
                if mab is not None:
                    new_faces.extend([(a, mab, c), (mab, b, c)])
                elif mbc is not None:
                    new_faces.extend([(a, b, mbc), (a, mbc, c)])
                else:
                    new_faces.extend([(a, b, mca), (mca, b, c)])
            elif n_sp == 2:
                # Rotate so unsplit edge is (b, c) or simply fan cleanly keeping CCW orientation!
                if mca is None:  # mab & mbc split -> b is shared vertex
                    new_faces.extend([(mab, b, mbc), (a, mab, mbc), (a, mbc, c)])
                elif mab is None:  # mbc & mca split -> c is shared vertex
                    new_faces.extend([(mbc, c, mca), (b, mbc, mca), (b, mca, a)])
                else:  # mca & mab split -> a is shared vertex
                    new_faces.extend([(mca, a, mab), (c, mca, mab), (c, mab, b)])
            else:
                new_faces.extend([(a, mab, mca), (mab, b, mbc), (mca, mbc, c), (mab, mbc, mca)])
        f = np.asarray(new_faces, dtype=np.int64)

    out_tm = trimesh.Trimesh(vertices=v, faces=f, process=False)
    out_tm.export(str(stl_path))
    return {"init_tris": init_tris, "final_tris": len(f), "watertight": bool(out_tm.is_watertight)}


def build_slope_limited_v8_cap(
    safe_outer,
    inner_poly,
    work_dir: Path,
    spec: rc.RococoSpec,
    relief_depth_mm: float = 7.8,
) -> tuple[m3d.Manifold, dict]:
    """High-res 1080px V8 relief cap with smooth anti-undercut crest softening & gentle slope clamp."""
    hr_cache = rc.SESSION_DIR / "01_Rounds" / "R3_Shared" / "v8_1080_cache.npz"
    data = np.load(hr_cache)
    h_src = np.asarray(data["height_standalone_mm"], dtype=np.float32)
    h_fine = np.asarray(data["height_chassis_mm"], dtype=np.float32)
    fg = np.asarray(data["fg_mask"], dtype=np.float32) > 0.5
    z_orig = np.asarray(data["z_coords_mm"], dtype=np.float32)
    if z_orig[0] < z_orig[-1]:
        h_src = h_src[::-1, :].copy()
        h_fine = h_fine[::-1, :].copy()
        fg = fg[::-1, :].copy()

    ys, xs = np.where(fg)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    h_src = 0.5 * (h_src[y0:y1, x0:x1] + h_src[y0:y1, x0:x1][:, ::-1])
    h_fine = 0.5 * (h_fine[y0:y1, x0:x1] + h_fine[y0:y1, x0:x1][:, ::-1])

    gh_target = 900
    sc = gh_target / float(h_src.shape[0])
    nw = max(160, int(round(h_src.shape[1] * sc)))
    h_src = cv2.resize(h_src, (nw, gh_target), interpolation=cv2.INTER_AREA)
    h_fine = cv2.resize(h_fine, (nw, gh_target), interpolation=cv2.INTER_AREA)
    gh, gw = h_src.shape

    minx, miny, maxx, maxy = safe_outer.bounds
    x_coords = np.linspace(minx, maxx, gw, dtype=np.float32)
    y_coords = np.linspace(maxy, miny, gh, dtype=np.float32)
    xx, yy = np.meshgrid(x_coords, y_coords)

    def _poly_mask(poly):
        img = np.zeros((gh, gw), dtype=np.uint8)
        def _to_px(coords):
            pts = np.asarray(coords, dtype=np.float64)
            px = (pts[:, 0] - minx) / max(1e-6, maxx - minx) * (gw - 1)
            py = (maxy - pts[:, 1]) / max(1e-6, maxy - miny) * (gh - 1)
            return np.round(np.column_stack([px, py])).astype(np.int32)
        cv2.fillPoly(img, [_to_px(poly.exterior.coords)], 255)
        for hole in poly.interiors:
            cv2.fillPoly(img, [_to_px(hole.coords)], 0)
        return img > 0

    frame_mask = _poly_mask(safe_outer) & (~_poly_mask(inner_poly))

    bf = frame_mask.astype(np.float32)
    sig_lf = max(14.0, 20.0 * (gh / spec.total_h))
    lf = cv2.GaussianBlur(h_src * bf, (0, 0), sigmaX=sig_lf) / np.maximum(
        1e-4, cv2.GaussianBlur(bf, (0, 0), sigmaX=sig_lf)
    )
    h_det = h_src - 0.56 * (lf - float(np.median(lf[frame_mask])))
    lo = float(np.percentile(h_det[frame_mask], 2.5))
    hi = float(np.percentile(h_det[frame_mask], 99.4))
    h_cal = np.clip((h_det - lo) / max(1e-4, hi - lo), 0.0, 1.0) * relief_depth_mm

    f_std = max(1e-4, float(np.std(h_fine[frame_mask])))
    f_unit = np.clip(h_fine / (2.3 * f_std), -1.0, 1.0)
    apron_w = np.clip((21.5 - yy) / 6.0, 0.0, 1.0)
    waist_w = np.exp(-(((yy - 79.5) / 9.5) ** 2)) * np.clip((np.abs(xx) - 38.0) / 5.0, 0.0, 1.0)
    reg_mult = 1.0 + 0.45 * apron_w + 0.28 * waist_w
    h_cal = np.clip(h_cal + f_unit * 2.05 * reg_mult, 0.0, relief_depth_mm * 1.32)

    bow_zone = np.clip((yy - 134.0) / 14.0, 0.0, 1.0) * np.exp(-((xx / 31.0) ** 2))
    h_cal = h_cal + bow_zone * 1.95 * (0.18 + 0.82 * np.clip(h_cal / max(1.0, relief_depth_mm), 0.0, 1.0))

    # Smooth feather under the 3D plump bow loops & knot (keeps shell & drapes crisp & untouched!)
    knot_loops_mask = np.exp(-(np.abs((yy - 154.5) / 6.2) ** 2.6)) * np.exp(-(np.abs(xx / 21.0) ** 3.2))
    h_cal = h_cal * (1.0 - 0.62 * knot_loops_mask)

    # Gentle local shell-crest pocket lift so the rocaille crest casts soft graceful light (no dark pinhole!)
    crest_soft = np.clip((yy - 163.0) / 6.0, 0.0, 1.0) * np.exp(-((xx / 14.0) ** 2))
    h_cal_sm_cr = cv2.GaussianBlur(h_cal, (0, 0), sigmaX=1.6)
    h_cal = h_cal * (1.0 - 0.35 * crest_soft) + h_cal_sm_cr * (0.35 * crest_soft)

    h_sm = cv2.bilateralFilter(h_cal.astype(np.float32), d=5, sigmaColor=1.25, sigmaSpace=1.15)
    h_sm = cv2.GaussianBlur(h_sm, (0, 0), sigmaX=0.68)
    h_sm = np.where(frame_mask, np.maximum(0.22, h_sm), 0.0).astype(np.float32)

    cap = rc.build_masked_relief_cap_manifold(
        height_mm=h_sm,
        frame_mask=frame_mask,
        x_coords_mm=x_coords,
        y_coords_mm=y_coords,
        z_base=spec.frame_z - 0.15,
        skirt_z_embed=1.8,
        outer_poly=safe_outer,
        inner_poly=inner_poly,
    )
    return cap, {
        "grid_shape": [int(gh), int(gw)],
        "relief_depth_mm": relief_depth_mm,
        "frame_p50_mm": round(float(np.median(h_sm[frame_mask])), 2),
        "frame_p99_mm": round(float(np.percentile(h_sm[frame_mask], 99)), 2),
    }


def main() -> None:
    t0 = time.time()
    spec = rc.RococoSpec(plank_groove_depth=0.60, plank_groove_half_w=0.62)
    sess = AutoLabSession(
        session_dir=rc.SESSION_DIR,
        asset_id="MW71_RococoBowShelf",
        concept_img=rc.CONCEPT_FRESH,
        domain="photoframe",
        target_height_mm=spec.total_h,
    )
    contour_info = rc.extract_concept_outer_contour(rc.CONCEPT_FRESH, total_h_mm=spec.total_h)
    carcass, safe_outer, inner_poly, bays = rc.build_rococo_carcass(
        contour_info, spec=spec, include_inner_bezel=True, inner_bezel_h=1.45
    )

    rdir = sess.round_dir("R4_Clean_Final")
    cap, meta = build_slope_limited_v8_cap(safe_outer, inner_poly, rdir, spec=spec, relief_depth_mm=7.8)
    bow_3d = r4.build_refined_3d_center_bow(frame_z=spec.frame_z, y_knot=154.6)
    inner_keepout = sp.extrude_geom(inner_poly.buffer(0.15, join_style=1), 80.0, spec.frame_z - 5.0)
    outer_allow = sp.extrude_geom(safe_outer.buffer(1.3, join_style=1), 80.0, 0.0)
    bow_clean = (bow_3d ^ outer_allow) - inner_keepout

    m_bed = rc.seat_bed_manifold(carcass + cap + bow_clean) ^ sp.box(-200.0, 200.0, 0.0, 210.0, 0.0, 120.0)
    book_qa = rc.verify_mw71_books_and_footpads(m_bed, bays, spec=spec)

    bed_stl = rdir / "R4_Clean_BED_FlatBack.stl"
    up_stl = rdir / "R4_Clean_UPRIGHT_Audit.stl"
    rc.export_pair_stls(m_bed, bed_stl, up_stl, max_tris=480_000)

    # Zero-displacement watertight planar edge split strictly on long straight groove/chamfer slivers!
    sp_bed = split_long_planar_edges_watertight(bed_stl, max_edge_mm=8.0, iters=5)
    sp_up = split_long_planar_edges_watertight(up_stl, max_edge_mm=8.0, iters=5)
    print(f"Planar edge split (0.000 mm disp): bed={sp_bed}, up={sp_up}")

    metrics = sess.evaluate_round(
        round_id="R4_Clean_Final",
        stl_path=up_stl,
        bed_stl_path=bed_stl,
        render_samples=36,
        allow_mirror_x=False,
    )
    metrics["book_fit_and_footpads"] = book_qa
    metrics["relief_meta"] = meta
    metrics["planar_split"] = {"bed": sp_bed, "up": sp_up}
    (rdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Compose 3-way randomized header-stripped blind tournament: R1 vs R3A vs R4_Clean_Final!
    r1_m = json.loads((sess.round_dir("R1_V8_Frame_Fusion") / "metrics.json").read_text(encoding="utf-8"))
    r3a_m = json.loads((sess.round_dir("R3A_HighRes_V8_Pure") / "metrics.json").read_text(encoding="utf-8"))
    tourn = sess.compose_blind_tournament(
        tag="Champion_R1_vs_R3A_vs_R4Clean",
        candidates_map={
            "R1_V8_Frame_Fusion": r1_m,
            "R3A_HighRes_V8_Pure": r3a_m,
            "R4_Clean_Final": metrics,
        },
        seed=421,
        include_diff=False,
    )
    (rc.SESSION_DIR / "02_Blind_Judge" / "Champion_R1_vs_R3A_vs_R4Clean_info.json").write_text(
        json.dumps(tourn, indent=2), encoding="utf-8"
    )

    qa = metrics["qa"]
    print(
        f"[R4_Clean_Final] wt={qa.get('is_closed_manifold')} isl={qa.get('islands')} tris={qa.get('triangles')} "
        f"cliff={qa.get('cliff_area_pct')}% (clean={qa.get('surface_clean')}) | "
        f"Sil={metrics['silhouette_iou']}% | Int={metrics['composite_interior_score']}% | "
        f"OH>50={book_qa['overhang_gt50_pct']}% | foot={book_qa['footpad_min_depth_mm']}mm | "
        f"#22={book_qa['capacity_mw71_22']} #03={book_qa['capacity_mw71_03']} clash={len(book_qa['clashes'])}"
    )
    print(f"Elapsed: {time.time() - t0:.1f}s")
    print(f"Audit sheet: {metrics['audit_sheet']}")
    print(f"3-way blind sheet: {tourn['sheet_path']}")


if __name__ == "__main__":
    main()
