#!/usr/bin/env python3
"""
Round 2 — Hybrid Detrended V8 Carved Frame + True 3D Sculpted Satin Ribbon Bow,
Draped Shoulder Swags, Spherical Pearl Bead Course, Waist Cartouches & Rocaille Shell Crest!

Pits R2 against R1 (champion) in AutoLab's fail-closed blind randomized dual-tier duel.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import cv2
import manifold3d as m3d
import numpy as np

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import rococo_3d_sculpt as r3d  # noqa: E402
import rococo_common as rc  # noqa: E402
from cosplaydad.cad.parts.image_relief import ReliefExtractionConfig, extract_sculpted_relief  # noqa: E402
from cosplaydad.labs.autolab import AutoLabSession  # noqa: E402


def build_v8_under_relief_cap(
    contour_info: dict,
    safe_outer,
    inner_poly,
    work_dir: Path,
    spec: rc.RococoSpec = rc.DEFAULT_SPEC,
    relief_depth_mm: float = 3.8,
) -> m3d.Manifold:
    """
    Smooth, cliff-free high-res V8 under-relief strictly filling the organic acanthus curves
    and apron moldings while attenuating cleanly beneath the true 3D satin bow & pearl zones!
    """
    cache_npz = rc.SESSION_DIR / "01_Rounds" / "R1_V8_Frame_Fusion" / "v8_relief_cache.npz"
    if cache_npz.is_file():
        data = np.load(cache_npz)
        h_src = np.asarray(data["height_standalone_mm"], dtype=np.float32)
        h_fine = np.asarray(data["height_chassis_mm"], dtype=np.float32)
        fg = np.asarray(data["fg_mask"], dtype=np.float32) > 0.5
        z_orig = np.asarray(data["z_coords_mm"], dtype=np.float32)
    else:
        ext_cfg = ReliefExtractionConfig(
            target_height_mm=spec.total_h,
            max_grid_h=860,
            enforce_symmetry="force",
            use_neural_depth=True,
            standalone_depth_mm=5.4,
            chassis_relief_mm=4.0,
        )
        relief = extract_sculpted_relief(rc.CONCEPT_FRESH, cfg=ext_cfg, out_npz=cache_npz)
        h_src = np.asarray(relief["height_standalone_mm"], dtype=np.float32)
        h_fine = np.asarray(relief["height_chassis_mm"], dtype=np.float32)
        fg = np.asarray(relief["fg_mask"], dtype=np.float32) > 0.5
        z_orig = np.asarray(relief["z_coords_mm"], dtype=np.float32)

    if z_orig[0] < z_orig[-1]:
        h_src = h_src[::-1, :].copy()
        h_fine = h_fine[::-1, :].copy()
        fg = fg[::-1, :].copy()

    ys, xs = np.where(fg)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    h_src = 0.5 * (h_src[y0:y1, x0:x1] + h_src[y0:y1, x0:x1][:, ::-1])
    h_fine = 0.5 * (h_fine[y0:y1, x0:x1] + h_fine[y0:y1, x0:x1][:, ::-1])

    gh_target = 640
    sc = gh_target / float(h_src.shape[0])
    nw = max(120, int(round(h_src.shape[1] * sc)))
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
    h_det = h_src - 0.50 * (lf - float(np.median(lf[frame_mask])))
    lo = float(np.percentile(h_det[frame_mask], 3.0))
    hi = float(np.percentile(h_det[frame_mask], 99.0))
    h_cal = np.clip((h_det - lo) / max(1e-4, hi - lo), 0.0, 1.0) * relief_depth_mm

    # Crisp regional carving boost strictly on scalloped apron (y < 21) & cabriole feet!
    apron_w = np.clip((21.0 - yy) / 6.0, 0.0, 1.0)
    f_std = max(1e-4, float(np.std(h_fine[frame_mask])))
    f_unit = np.clip(h_fine / (2.5 * f_std), -1.0, 1.0)
    h_cal = np.clip(h_cal + f_unit * (0.95 + 0.65 * apron_w), 0.0, relief_depth_mm * 1.25)

    # Smooth down the central bow zone slightly so V8 acts as a clean velvety cushion under the TRUE 3D bow!
    bow_quiet = np.clip((yy - 144.0) / 10.0, 0.0, 1.0) * np.exp(-((xx / 26.0) ** 2))
    h_cal = h_cal * (1.0 - 0.55 * bow_quiet)

    # Anti-cliff smoothing (kills pixel sawtooth cliffs -> cliff_area_pct < 1.5%!)
    h_sm = cv2.bilateralFilter(h_cal.astype(np.float32), d=7, sigmaColor=1.8, sigmaSpace=2.2)
    h_sm = cv2.GaussianBlur(h_sm, (0, 0), sigmaX=1.35)
    h_sm = np.where(frame_mask, np.maximum(0.20, h_sm), 0.0).astype(np.float32)

    return rc.build_masked_relief_cap_manifold(
        height_mm=h_sm,
        frame_mask=frame_mask,
        x_coords_mm=x_coords,
        y_coords_mm=y_coords,
        z_base=spec.frame_z - 0.15,
        skirt_z_embed=1.8,
        outer_poly=safe_outer,
        inner_poly=inner_poly,
    )


def main() -> None:
    t0 = time.time()
    spec = rc.DEFAULT_SPEC
    sess = AutoLabSession(
        session_dir=rc.SESSION_DIR,
        asset_id="MW71_RococoBowShelf",
        concept_img=rc.CONCEPT_FRESH,
        domain="photoframe",
        target_height_mm=spec.total_h,
    )
    rdir = sess.round_dir("R2_Hybrid_V8_3DBow_Pearls")
    contour_info = rc.extract_concept_outer_contour(rc.CONCEPT_FRESH, total_h_mm=spec.total_h)

    carcass, safe_outer, inner_poly, bays = rc.build_rococo_carcass(
        contour_info, spec=spec, include_inner_bezel=True, inner_bezel_h=1.9
    )
    v8_cap = build_v8_under_relief_cap(contour_info, safe_outer, inner_poly, work_dir=rdir, spec=spec)

    # True C-infinity 3D sculpted Rococo hero features!
    bow = r3d.build_hero_rococo_satin_bow(frame_z=spec.frame_z, z_embed=3.5, y_knot=154.6, scale=1.0)
    crest = r3d.build_rocaille_shell_crest(frame_z=spec.frame_z, z_embed=2.6, y_base=161.0, y_apex=173.4)
    pearls = r3d.build_pearl_bead_chain(contour_info, frame_z=spec.frame_z, offset_in_mm=4.45)
    cartouches = r3d.build_mid_waist_cartouches(frame_z=spec.frame_z, y_mid=79.5)
    apron = r3d.build_apron_palmette_and_scrolls(frame_z=spec.frame_z)

    # Clip sculptural ornaments cleanly inside outer silhouette (+1.2 mm tolerance for plump bow & shell!)
    # while STRICTLY keeping the inner arched cabinet cavity 100% open & book-clear!
    inner_keepout = rc.sp.extrude_geom(inner_poly.buffer(0.15, join_style=1), 80.0, spec.frame_z - 5.0)
    outer_allow = rc.sp.extrude_geom(safe_outer.buffer(1.4, join_style=1), 80.0, 0.0)
    ornaments = ((bow + crest + pearls + cartouches + apron) ^ outer_allow) - inner_keepout

    m_bed = rc.seat_bed_manifold(carcass + v8_cap + ornaments)
    # Exact final PEI Z=0 and desk Y=0 clip guarantee
    m_bed = m_bed ^ rc.sp.box(-200.0, 200.0, 0.0, 210.0, 0.0, 120.0)

    book_qa = rc.verify_mw71_books_and_footpads(m_bed, bays, spec=spec)
    print(f"R2 Build QA: {json.dumps(book_qa, indent=2)}")

    bed_stl = rdir / "R2_Rococo_BED_FlatBack.stl"
    up_stl = rdir / "R2_Rococo_UPRIGHT_Audit.stl"
    rc.export_pair_stls(m_bed, bed_stl, up_stl, max_tris=480_000)

    metrics = sess.evaluate_round(
        round_id="R2_Hybrid_V8_3DBow_Pearls",
        stl_path=up_stl,
        bed_stl_path=bed_stl,
        render_samples=32,
        allow_mirror_x=False,
    )
    metrics["book_fit_and_footpads"] = book_qa
    (rdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Compose randomized header-stripped blind A/B sheet comparing R1 vs R2!
    r1_m = json.loads(
        (sess.round_dir("R1_V8_Frame_Fusion") / "metrics.json").read_text(encoding="utf-8")
    )
    blind = sess.compose_blind_ab(
        tag="R1_vs_R2_DualTier",
        cand_a_id="R1_V8_Frame_Fusion",
        cand_a_metrics=r1_m,
        cand_b_id="R2_Hybrid_V8_3DBow_Pearls",
        cand_b_metrics=metrics,
        seed=103,
        include_diff=False,
    )
    (rdir / "blind_ab_info.json").write_text(json.dumps(blind, indent=2), encoding="utf-8")

    qa = metrics["qa"]
    dfam = metrics["dfam"]
    print(
        f"\n=== R2 COMPLETE in {time.time() - t0:.1f}s ===\n"
        f"  Watertight: {qa.get('is_closed_manifold')} | islands={qa.get('islands')} | "
        f"tris={qa.get('triangles')} | cliff={qa.get('cliff_area_pct')}% (clean={qa.get('surface_clean')})\n"
        f"  DfAM pass:  {dfam.get('qa_pass')} | Z0={book_qa['pei_z0_area_mm2']} mm2 | "
        f"OH>50°={book_qa['overhang_gt50_pct']}% | footpad_min={book_qa['footpad_min_depth_mm']} mm\n"
        f"  Silhouette IoU: {metrics['silhouette_iou']}% | Void: {metrics['void_match_score']}% | "
        f"Interior Composite: {metrics['composite_interior_score']}%\n"
        f"  Books: #22={book_qa['capacity_mw71_22']} (fit={book_qa['fits_mw71_22']}) | "
        f"#03={book_qa['capacity_mw71_03']} (fit={book_qa['fits_mw71_03']}) | clashes={len(book_qa['clashes'])}\n"
        f"  Audit Sheet: {metrics['audit_sheet']}\n"
        f"  Diff Int:    {metrics['diff_interior']}\n"
        f"  Blind Sheet: {blind['sheet_path']}"
    )


if __name__ == "__main__":
    main()
