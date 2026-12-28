#!/usr/bin/env python3
"""
Round 1 — Parametric Rococo Carcass + High-Res Detrended V8 Relief Fusion
($0 credits, zero Tripo, flat PEI back Z = 0.000 mm, 0 supports, 0 brim).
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

import rococo_common as rc  # noqa: E402
from cosplaydad.cad.parts.image_relief import ReliefExtractionConfig, extract_sculpted_relief  # noqa: E402
from cosplaydad.labs.autolab import AutoLabSession  # noqa: E402


def build_v8_frame_relief_cap(
    contour_info: dict,
    safe_outer,
    inner_poly,
    work_dir: Path,
    spec: rc.RococoSpec = rc.DEFAULT_SPEC,
    relief_depth_mm: float = 5.4,
    bow_boost_mm: float = 2.4,
    macro_detrend_strength: float = 0.52,
    smooth_sigma_px: float = 1.15,
    max_grid_h: int = 860,
) -> tuple[m3d.Manifold, dict]:
    """Extract detrended V8 relief from the isolated clay master & fuse onto the frame face."""
    diag_p = work_dir / "v8_relief_diagnostic.jpg"
    npz_p = work_dir / "v8_relief_cache.npz"

    ext_cfg = ReliefExtractionConfig(
        target_height_mm=spec.total_h,
        max_grid_h=max_grid_h,
        enforce_symmetry="force",
        use_neural_depth=True,
        standalone_depth_mm=relief_depth_mm,
        chassis_relief_mm=max(4.0, relief_depth_mm * 0.72),
        w_macro=0.30,
        w_poisson=0.28,
        w_mid_cavity=0.24,
        w_fine_detail=0.18,
        rolling_guidance_iters=2,
        rolling_sigma_s_px=2.2,
        nyquist_aa_mm=0.22,
        shock_iters=1,
        cavity_contrast_gamma=1.22,
        flat_polish_strength=0.14,
    )
    relief = extract_sculpted_relief(rc.CONCEPT_FRESH, cfg=ext_cfg, out_diagnostic_img=diag_p, out_npz=npz_p)

    h_src = np.asarray(relief["height_standalone_mm"], dtype=np.float32).copy()
    h_fine = np.asarray(relief["height_chassis_mm"], dtype=np.float32).copy()
    fg = np.asarray(relief["fg_mask"], dtype=np.float32) > 0.5
    z_orig = np.asarray(relief["z_coords_mm"], dtype=np.float32)
    # Ensure row 0 = top (+Y)
    if z_orig[0] < z_orig[-1]:
        h_src = h_src[::-1, :].copy()
        h_fine = h_fine[::-1, :].copy()
        fg = fg[::-1, :].copy()

    # Tight-crop to outer foreground bbox so 10px margin doesn't compress frame relief
    ys, xs = np.where(fg)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    h_src = h_src[y0:y1, x0:x1]
    h_fine = h_fine[y0:y1, x0:x1]
    fg = fg[y0:y1, x0:x1]

    # Exact symmetric average across X (left/right Rococo balance!)
    h_src = 0.5 * (h_src + h_src[:, ::-1])
    h_fine = 0.5 * (h_fine + h_fine[:, ::-1])
    fg = fg | fg[:, ::-1]

    # Downsample slightly for fast clean watertight boolean (~320-400k tris, zero raster noise)
    gh_target = 620
    if h_src.shape[0] > gh_target:
        sc = gh_target / float(h_src.shape[0])
        nw = max(120, int(round(h_src.shape[1] * sc)))
        h_src = cv2.resize(h_src, (nw, gh_target), interpolation=cv2.INTER_AREA)
        h_fine = cv2.resize(h_fine, (nw, gh_target), interpolation=cv2.INTER_AREA)
        fg = cv2.resize(fg.astype(np.uint8) * 255, (nw, gh_target), interpolation=cv2.INTER_NEAREST) > 127

    gh, gw = h_src.shape
    minx, miny, maxx, maxy = safe_outer.bounds
    x_coords = np.linspace(minx, maxx, gw, dtype=np.float32)
    y_coords = np.linspace(maxy, miny, gh, dtype=np.float32)  # row 0 = +Y top!
    xx, yy = np.meshgrid(x_coords, y_coords)

    # Build exact 2D frame mask by rasterizing (safe_outer - inner_poly) onto the relief grid!
    def _poly_mask(poly, val=255):
        img = np.zeros((gh, gw), dtype=np.uint8)
        def _to_px(coords):
            pts = np.asarray(coords, dtype=np.float64)
            px = (pts[:, 0] - minx) / max(1e-6, maxx - minx) * (gw - 1)
            py = (maxy - pts[:, 1]) / max(1e-6, maxy - miny) * (gh - 1)
            return np.round(np.column_stack([px, py])).astype(np.int32)
        cv2.fillPoly(img, [_to_px(poly.exterior.coords)], val)
        for hole in poly.interiors:
            cv2.fillPoly(img, [_to_px(hole.coords)], 0)
        return img > 0

    m_outer = _poly_mask(safe_outer)
    m_inner = _poly_mask(inner_poly)
    frame_mask = m_outer & (~m_inner)

    # Detrend low-frequency corner-vs-rail neural depth strictly across frame pixels!
    bf = frame_mask.astype(np.float32)
    if macro_detrend_strength > 1e-3 and frame_mask.sum() > 500:
        sig_lf = max(14.0, 20.0 * (gh / spec.total_h))
        lf = cv2.GaussianBlur(h_src * bf, (0, 0), sigmaX=sig_lf) / np.maximum(
            1e-4, cv2.GaussianBlur(bf, (0, 0), sigmaX=sig_lf)
        )
        h_det = h_src - macro_detrend_strength * (lf - float(np.median(lf[frame_mask])))
    else:
        h_det = h_src.copy()

    # Normalize cleanly into [0, relief_depth_mm] across ornate frame pixels
    lo = float(np.percentile(h_det[frame_mask], 3.0))
    hi = float(np.percentile(h_det[frame_mask], 99.2))
    h_cal = np.clip((h_det - lo) / max(1e-4, hi - lo), 0.0, 1.0) * relief_depth_mm

    # Crisp fine carving booster (pearls, acanthus veins, apron scrolls, ribbon pleats!)
    f_std = max(1e-4, float(np.std(h_fine[frame_mask])))
    f_unit = np.clip(h_fine / (2.5 * f_std), -1.0, 1.0)
    h_cal = np.clip(h_cal + f_unit * 1.45, 0.0, relief_depth_mm * 1.25)

    # Gentle spatial boost strictly on upper bow & crest crown (y >= 134 mm, plump sculpted centerpiece!)
    bow_zone = np.clip((yy - 134.0) / 14.0, 0.0, 1.0) * np.exp(-((xx / 28.0) ** 2))
    h_cal = h_cal + bow_zone * bow_boost_mm * (0.28 + 0.72 * np.clip(h_cal / max(1.0, relief_depth_mm), 0.0, 1.0))

    # Anti-cliff smoothing (bilateral preserves sharp pearl domes while killing vertical pixel spikes!)
    h_sm = cv2.bilateralFilter(h_cal.astype(np.float32), d=5, sigmaColor=1.4, sigmaSpace=1.6)
    if smooth_sigma_px > 0.1:
        h_sm = cv2.GaussianBlur(h_sm, (0, 0), sigmaX=smooth_sigma_px)
    h_sm = np.where(frame_mask, np.maximum(0.25, h_sm), 0.0).astype(np.float32)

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
    meta = {
        "grid_shape": [int(gh), int(gw)],
        "relief_depth_mm": relief_depth_mm,
        "bow_boost_mm": bow_boost_mm,
        "frame_height_p50_mm": round(float(np.median(h_sm[frame_mask])), 2),
        "frame_height_p99_mm": round(float(np.percentile(h_sm[frame_mask], 99)), 2),
        "diag_img": str(diag_p),
    }
    return cap, meta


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
    bp = sess.extract_blueprint()
    print(f"Blueprint extracted: aspect={bp.get('aspect_ratio')}, height={spec.total_h}mm")

    rdir = sess.round_dir("R1_V8_Frame_Fusion")
    contour_info = rc.extract_concept_outer_contour(rc.CONCEPT_FRESH, total_h_mm=spec.total_h)
    print(f"Concept contour: {contour_info['width_mm']:.2f} x {contour_info['height_mm']:.2f} mm")

    carcass, safe_outer, inner_poly, bays = rc.build_rococo_carcass(
        contour_info, spec=spec, include_inner_bezel=True, inner_bezel_h=1.4
    )
    cap, r_meta = build_v8_frame_relief_cap(
        contour_info, safe_outer, inner_poly, work_dir=rdir, spec=spec
    )
    m_raw = carcass + cap
    m_bed = rc.seat_bed_manifold(m_raw)
    book_qa = rc.verify_mw71_books_and_footpads(m_bed, bays, spec=spec)
    print(f"R1 Build QA: {json.dumps(book_qa, indent=2)}")

    bed_stl = rdir / "R1_Rococo_BED_FlatBack.stl"
    up_stl = rdir / "R1_Rococo_UPRIGHT_Audit.stl"
    rc.export_pair_stls(m_bed, bed_stl, up_stl, max_tris=460_000)

    metrics = sess.evaluate_round(
        round_id="R1_V8_Frame_Fusion",
        stl_path=up_stl,
        bed_stl_path=bed_stl,
        render_samples=32,
        allow_mirror_x=False,
    )
    metrics["book_fit_and_footpads"] = book_qa
    metrics["relief_meta"] = r_meta
    (rdir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    sess.record_baseline(
        round_id="R1_V8_Frame_Fusion",
        metrics=metrics,
        technique="parametric_carcass_plus_detrended_v8_frame_relief",
        hypothesis="Exact concept-matched S-curve parametric carcass + beadboard bays + detrended V8 relief cap",
    )

    qa = metrics["qa"]
    dfam = metrics["dfam"]
    print(
        f"\n=== R1 COMPLETE in {time.time() - t0:.1f}s ===\n"
        f"  Watertight: {qa.get('is_closed_manifold')} | islands={qa.get('islands')} | "
        f"tris={qa.get('triangles')} | cliff={qa.get('cliff_area_pct')}% (clean={qa.get('surface_clean')})\n"
        f"  DfAM pass:  {dfam.get('qa_pass')} | Z0={book_qa['pei_z0_area_mm2']} mm2 | "
        f"OH>50°={book_qa['overhang_gt50_pct']}% | footpad_min={book_qa['footpad_min_depth_mm']} mm\n"
        f"  Silhouette IoU: {metrics['silhouette_iou']}% | Void: {metrics['void_match_score']}% | "
        f"Interior Composite: {metrics['composite_interior_score']}%\n"
        f"  Books: #22={book_qa['capacity_mw71_22']} (fit={book_qa['fits_mw71_22']}) | "
        f"#03={book_qa['capacity_mw71_03']} (fit={book_qa['fits_mw71_03']}) | clashes={len(book_qa['clashes'])}\n"
        f"  Audit Sheet: {metrics['audit_sheet']}\n"
        f"  Diff Sil:    {metrics['diff_sil']}\n"
        f"  Diff Int:    {metrics['diff_interior']}"
    )


if __name__ == "__main__":
    main()
