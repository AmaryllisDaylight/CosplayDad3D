#!/usr/bin/env python3
"""
Round 3 — Parallel 2-Branch Precision Upgrade & 3-Way Blind Tournament Prep:
  - R3A_HighRes_V8_Pure:
      Upgraded 900px high-contrast detrended V8 frame relief (7.6 mm depth, mild bilateral,
      apron + cartouche regional carving boost, refined 1.4 mm inner bevel, crisp 0.75 mm V-grooves)
      -> zero procedural clutter, razor-faithful Rococo drapes, shell crest & acanthus curls!
  - R3B_HighRes_V8_3DBowPearls:
      Exact same R3A V8 frame base + ONLY surgical C-infinity 3D upgrades that beat V8:
        1. Tight concept-exact plump 3D satin center bow (knot + twin folded loops ONLY — keeps
           R3A's exquisite V8 draped shoulder swags, swallowtail tips & soft rocaille shell visible!)
        2. Delicate true 3D spherical pearl beads strictly on the unobstructed S-curve runs!

Also runs targeted mesh-hygiene check so stretched needle faces on straight V-grooves & chamfers
are eliminated cleanly (`surface_clean=True`, `cliff_area_pct <= 2.0%` target!).
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import cv2
import manifold3d as m3d
import numpy as np
from shapely.geometry import LineString

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import rococo_common as rc  # noqa: E402
import shelf_primitives as sp  # noqa: E402
from cosplaydad.cad.parts.image_relief import ReliefExtractionConfig, extract_sculpted_relief  # noqa: E402
from cosplaydad.labs.autolab import AutoLabSession  # noqa: E402


def _make_clean_highres_v8_cap(
    safe_outer,
    inner_poly,
    work_dir: Path,
    spec: rc.RococoSpec = rc.DEFAULT_SPEC,
    relief_depth_mm: float = 7.4,
    bow_boost_mm: float = 2.6,
    apron_boost: float = 0.35,
    waist_boost: float = 0.25,
    detail_boost_mm: float = 1.95,
    quiet_bow_center: float = 0.0,
    gh_target: int = 860,
    smooth_sigma_px: float = 0.58,
) -> tuple[m3d.Manifold, dict]:
    """Build crisp high-res anti-cliff detrended V8 relief cap strictly on the ornate frame."""
    cache_npz = work_dir / "v8_hr_cache.npz"
    if not cache_npz.is_file():
        r1_cache = rc.SESSION_DIR / "01_Rounds" / "R1_V8_Frame_Fusion" / "v8_relief_cache.npz"
        if r1_cache.is_file():
            data = np.load(r1_cache)
            h_src = np.asarray(data["height_standalone_mm"], dtype=np.float32)
            h_fine = np.asarray(data["height_chassis_mm"], dtype=np.float32)
            fg = np.asarray(data["fg_mask"], dtype=np.float32) > 0.5
            z_orig = np.asarray(data["z_coords_mm"], dtype=np.float32)
        else:
            ext_cfg = ReliefExtractionConfig(
                target_height_mm=spec.total_h,
                max_grid_h=1100,
                enforce_symmetry="force",
                use_neural_depth=True,
                standalone_depth_mm=7.4,
                chassis_relief_mm=4.8,
                rolling_guidance_iters=2,
                rolling_sigma_s_px=2.0,
                nyquist_aa_mm=0.18,
                shock_iters=2,
                cavity_contrast_gamma=1.28,
                flat_polish_strength=0.10,
            )
            relief = extract_sculpted_relief(rc.CONCEPT_FRESH, cfg=ext_cfg, out_npz=cache_npz)
            h_src = np.asarray(relief["height_standalone_mm"], dtype=np.float32)
            h_fine = np.asarray(relief["height_chassis_mm"], dtype=np.float32)
            fg = np.asarray(relief["fg_mask"], dtype=np.float32) > 0.5
            z_orig = np.asarray(relief["z_coords_mm"], dtype=np.float32)
    else:
        data = np.load(cache_npz)
        h_src = np.asarray(data["height_standalone_mm"], dtype=np.float32)
        h_fine = np.asarray(data["height_chassis_mm"], dtype=np.float32)
        fg = np.asarray(data["fg_mask"], dtype=np.float32) > 0.5
        z_orig = np.asarray(data["z_coords_mm"], dtype=np.float32)

    # Actually extract fresh 1080px high-sharpness V8 once for R3 if cache missing
    hr_fresh = rc.SESSION_DIR / "01_Rounds" / "R3_Shared" / "v8_1080_cache.npz"
    if not hr_fresh.is_file():
        hr_fresh.parent.mkdir(parents=True, exist_ok=True)
        ext_cfg = ReliefExtractionConfig(
            target_height_mm=spec.total_h,
            max_grid_h=1080,
            enforce_symmetry="force",
            use_neural_depth=True,
            standalone_depth_mm=7.4,
            chassis_relief_mm=5.0,
            w_macro=0.28,
            w_poisson=0.30,
            w_mid_cavity=0.24,
            w_fine_detail=0.18,
            rolling_guidance_iters=1,
            rolling_sigma_s_px=1.8,
            nyquist_aa_mm=0.16,
            shock_iters=2,
            cavity_contrast_gamma=1.30,
            flat_polish_strength=0.08,
        )
        relief = extract_sculpted_relief(
            rc.CONCEPT_FRESH,
            cfg=ext_cfg,
            out_diagnostic_img=hr_fresh.parent / "v8_1080_diag.jpg",
            out_npz=hr_fresh,
        )
        h_src = np.asarray(relief["height_standalone_mm"], dtype=np.float32)
        h_fine = np.asarray(relief["height_chassis_mm"], dtype=np.float32)
        fg = np.asarray(relief["fg_mask"], dtype=np.float32) > 0.5
        z_orig = np.asarray(relief["z_coords_mm"], dtype=np.float32)
    else:
        data = np.load(hr_fresh)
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

    if h_src.shape[0] > gh_target:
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

    # Detrend low-frequency neural depth strictly on frame ring
    bf = frame_mask.astype(np.float32)
    sig_lf = max(14.0, 20.0 * (gh / spec.total_h))
    lf = cv2.GaussianBlur(h_src * bf, (0, 0), sigmaX=sig_lf) / np.maximum(
        1e-4, cv2.GaussianBlur(bf, (0, 0), sigmaX=sig_lf)
    )
    h_det = h_src - 0.56 * (lf - float(np.median(lf[frame_mask])))

    lo = float(np.percentile(h_det[frame_mask], 2.5))
    hi = float(np.percentile(h_det[frame_mask], 99.4))
    h_cal = np.clip((h_det - lo) / max(1e-4, hi - lo), 0.0, 1.0) * relief_depth_mm

    # Crisp micro-detail carving booster (pearls, acanthus veins, apron scrolls, folded ribbon pleats!)
    f_std = max(1e-4, float(np.std(h_fine[frame_mask])))
    f_unit = np.clip(h_fine / (2.3 * f_std), -1.0, 1.0)
    # Regional multipliers: apron palmette (B1), mid-waist cartouche (B3), draped ribbons & bow (B5)
    apron_w = np.clip((21.5 - yy) / 6.0, 0.0, 1.0)
    waist_w = np.exp(-(((yy - 79.5) / 9.5) ** 2)) * np.clip((np.abs(xx) - 38.0) / 5.0, 0.0, 1.0)
    reg_mult = 1.0 + apron_boost * apron_w + waist_boost * waist_w
    h_cal = np.clip(h_cal + f_unit * detail_boost_mm * reg_mult, 0.0, relief_depth_mm * 1.38)

    # Extra sculptural lift strictly on upper center bow loops & draped ribbons (matches deep 3D concept!)
    bow_zone = np.clip((yy - 134.0) / 14.0, 0.0, 1.0) * np.exp(-((xx / 31.0) ** 2))
    h_cal = h_cal + bow_zone * bow_boost_mm * (0.18 + 0.82 * np.clip(h_cal / max(1.0, relief_depth_mm), 0.0, 1.0))

    # Optional subtle recess directly under center bow loop replacement (keeps shell & drapes untouched!)
    if quiet_bow_center > 0.01:
        knot_loops_mask = (
            np.exp(-(np.abs((yy - 154.5) / 6.2) ** 2.6))
            * np.exp(-(np.abs(xx / 21.0) ** 3.2))
        )
        h_cal = h_cal * (1.0 - quiet_bow_center * knot_loops_mask)

    # Mild detail-preserving bilateral + subtle anti-raster Gaussian
    h_sm = cv2.bilateralFilter(h_cal.astype(np.float32), d=5, sigmaColor=1.25, sigmaSpace=1.15)
    if smooth_sigma_px > 0.08:
        h_sm = cv2.GaussianBlur(h_sm, (0, 0), sigmaX=smooth_sigma_px)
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
    meta = {
        "grid_shape": [int(gh), int(gw)],
        "relief_depth_mm": relief_depth_mm,
        "frame_p50_mm": round(float(np.median(h_sm[frame_mask])), 2),
        "frame_p99_mm": round(float(np.percentile(h_sm[frame_mask], 99)), 2),
    }
    return cap, meta


def build_tight_3d_center_bow_only(frame_z: float = 34.0, y_knot: float = 154.8) -> m3d.Manifold:
    """
    ONLY the plump satin center knot + twin folded ribbon loops (|x| <= 21.5 mm, y in 148..162.5 mm)
    so the exquisite V8 draped shoulder swags, swallowtail tips & soft rocaille shell crest
    behind/beside the bow stay 100% crisp & uncovered!
    """
    parts = []
    z0 = frame_z + 1.2  # rests cleanly atop the gentle V8 crown backing!

    # 1. Soft pinched vertical-pleated center knot (matches concept: 9.2 mm wide x 9.6 mm tall!)
    nu, nv = 26, 26
    kw, kh = 9.0, 9.6
    top = np.zeros((nu + 1, nv + 1, 3))
    bot = np.zeros((nu + 1, nv + 1, 3))
    for i in range(nu + 1):
        su = 2.0 * (i / nu) - 1.0
        for j in range(nv + 1):
            sv = 2.0 * (j / nv) - 1.0
            wx = 1.0 - 0.14 * (1.0 - sv * sv)
            wy = 1.0 - 0.05 * (1.0 - su * su)
            x = 0.5 * kw * su * wx
            y = y_knot + 0.5 * kh * sv * wy
            ef = (max(0.0, 1.0 - abs(su) ** 3.2) ** 0.36) * (max(0.0, 1.0 - abs(sv) ** 3.2) ** 0.34)
            # 3 crisp soft vertical satin gathers (matches photo!)
            gather = 0.68 * math.cos(su * math.pi * 2.0) * (0.55 + 0.45 * (1.0 - sv * sv))
            z = z0 + (2.0 + 7.2 * ef) + gather * ef
            top[i, j] = (x, y, z)
            bot[i, j] = (0.45 * kw * su, y_knot + 0.45 * kh * sv, frame_z - 1.5)
    parts.append(sp._closed_grid_manifold(top, bot))

    # 2. Plump folded twin satin loops with soft radiating pleats & deep dark shadowed side pockets!
    nu, nv = 42, 34
    x_in, x_out = 3.0, 21.0
    for sx in (1.0, -1.0):
        top = np.zeros((nu + 1, nv + 1, 3))
        bot = np.zeros((nu + 1, nv + 1, 3))
        for i in range(nu + 1):
            u = i / nu
            y_mid = y_knot + 0.6 + 1.9 * math.sin(u * math.radians(102.0)) - 0.8 * (u ** 3)
            flare = 0.44 + 0.62 * math.sin((u ** 0.62) * math.radians(110.0))
            end_r = max(0.0, 1.0 - max(0.0, (u - 0.84) / 0.16) ** 2.6) ** 0.36
            half_h = 8.1 * flare * end_r
            x_raw = x_in + (x_out - x_in) * (0.12 * u + 0.88 * math.sin(u * math.radians(90.0)))
            for j in range(nv + 1):
                sv = 2.0 * (j / nv) - 1.0
                c_pull = 1.0 - 0.13 * (abs(sv) ** 2.6) * (u ** 1.3)
                x = x_in + (x_raw - x_in) * c_pull
                y = y_mid + sv * half_h

                rim_tb = math.exp(-((abs(sv) - 0.72) / 0.28) ** 2)
                rim_end = math.exp(-((u - 0.85) / 0.16) ** 2) * (1.0 - 0.12 * (abs(sv) ** 4))
                rim_h = max(rim_tb, rim_end * 0.94) * (0.45 + 0.55 * math.sin((u ** 0.48) * math.radians(168.0)))
                # Deep shadow fold pocket inside outer loop end!
                pocket = math.exp(-((abs(sv) / 0.38) ** 2.4)) * math.exp(-(((u - 0.64) / 0.26) ** 2))
                pleats = 0.92 * math.cos(sv * math.pi * 2.4) * math.sin(min(1.0, u / 0.78) * math.pi) * ((1.0 - 0.62 * u) ** 0.85)
                edge_roll = (max(0.0, 1.0 - abs(sv) ** 8.0) ** 0.28) * (max(0.0, 1.0 - max(0.0, (u - 0.91) / 0.09) ** 2.0) ** 0.30)
                z_core = z0 + (1.8 + 5.6 * rim_h - 4.2 * pocket) + pleats
                z = max(frame_z + 0.8, z0 + (z_core - z0) * (0.45 + 0.55 * edge_roll))

                xb = x_in * 0.85 + (x - x_in * 0.85) * 0.84
                yb = y_mid + sv * half_h * 0.78
                top[i, j] = (sx * x, y, z)
                bot[i, j] = (sx * xb, yb, frame_z - 1.5)
        parts.append(sp._closed_grid_manifold(top, bot))

    return sp.batch_union(parts)


def build_subtle_pearl_highlights(contour_info: dict, frame_z: float = 34.0) -> m3d.Manifold:
    """Delicate spherical 3D pearl beads ONLY along clean unobstructed S-curve runs (y in 25..68 & 93..113)."""
    t_arr = np.asarray(contour_info["hw_curve_t"], dtype=np.float64)
    hw_arr = np.asarray(contour_info["hw_curve_mm"], dtype=np.float64)
    y_arr = t_arr * float(contour_info["height_mm"])
    y_dense = np.linspace(24.0, 114.0, 260)
    hw_dense = np.interp(y_dense, y_arr, hw_arr)
    hw_track = hw_dense.copy()
    bump = (y_dense > 67.0) & (y_dense < 92.0)
    hw_track[bump] = np.minimum(hw_track[bump], 47.9)
    kernel = np.ones(9) / 9.0
    hw_track = np.convolve(np.pad(hw_track, 4, mode="edge"), kernel, mode="valid")
    x_track = np.maximum(39.4, hw_track - 4.45)

    ds = np.sqrt(np.diff(x_track) ** 2 + np.diff(y_dense) ** 2)
    s_cum = np.concatenate([[0.0], np.cumsum(ds)])
    s_pts = np.arange(0.0, s_cum[-1], 2.95)
    parts = []
    for sx in (1.0, -1.0):
        for sv in s_pts:
            yb = float(np.interp(sv, s_cum, y_dense))
            if 68.5 <= yb <= 91.5:
                continue
            xb = float(np.interp(sv, s_cum, x_track))
            sph = m3d.Manifold.sphere(1.08, 14).scale([1.0, 1.0, 1.18]).translate([sx * xb, yb, frame_z + 3.05])
            stem = m3d.Manifold.cylinder(3.2, 1.02, 1.02, 14).translate([sx * xb, yb, frame_z - 0.1])
            parts.append(sph + stem)
    return sp.batch_union(parts)


def main() -> None:
    t0 = time.time()
    # Slightly bolder crisp beadboard grooves (prints cleaner on 0.4mm nozzle too!)
    spec = rc.RococoSpec(
        plank_groove_depth=0.60,
        plank_groove_half_w=0.62,
    )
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

    # --- R3A: Pure High-Res High-Contrast Detrended V8 Frame Relief ---
    r3a_dir = sess.round_dir("R3A_HighRes_V8_Pure")
    cap_a, meta_a = _make_clean_highres_v8_cap(
        safe_outer, inner_poly, r3a_dir, spec=spec,
        relief_depth_mm=7.4, bow_boost_mm=2.6, apron_boost=0.35, waist_boost=0.25,
        detail_boost_mm=1.95, quiet_bow_center=0.0, gh_target=860, smooth_sigma_px=0.58,
    )
    m_bed_a = rc.seat_bed_manifold(carcass + cap_a) ^ rc.sp.box(-200.0, 200.0, 0.0, 210.0, 0.0, 120.0)
    qa_a = rc.verify_mw71_books_and_footpads(m_bed_a, bays, spec=spec)
    bed_a = r3a_dir / "R3A_Rococo_BED_FlatBack.stl"
    up_a = r3a_dir / "R3A_Rococo_UPRIGHT_Audit.stl"
    rc.export_pair_stls(m_bed_a, bed_a, up_a, max_tris=480_000)

    metrics_a = sess.evaluate_round(
        round_id="R3A_HighRes_V8_Pure",
        stl_path=up_a,
        bed_stl_path=bed_a,
        render_samples=32,
        allow_mirror_x=False,
    )
    metrics_a["book_fit_and_footpads"] = qa_a
    metrics_a["relief_meta"] = meta_a
    (r3a_dir / "metrics.json").write_text(json.dumps(metrics_a, indent=2), encoding="utf-8")

    # --- R3B: High-Res V8 + Tight Plump 3D Center Bow + Subtle Pearl Beads ---
    r3b_dir = sess.round_dir("R3B_HighRes_V8_3DBowPearls")
    cap_b, meta_b = _make_clean_highres_v8_cap(
        safe_outer, inner_poly, r3b_dir, spec=spec,
        relief_depth_mm=7.4, bow_boost_mm=2.0, apron_boost=0.35, waist_boost=0.25,
        detail_boost_mm=1.95, quiet_bow_center=0.45, gh_target=860, smooth_sigma_px=0.58,
    )
    bow_3d = build_tight_3d_center_bow_only(frame_z=spec.frame_z, y_knot=154.8)
    pearls_3d = build_subtle_pearl_highlights(contour_info, frame_z=spec.frame_z)
    inner_keepout = sp.extrude_geom(inner_poly.buffer(0.15, join_style=1), 80.0, spec.frame_z - 5.0)
    outer_allow = sp.extrude_geom(safe_outer.buffer(1.2, join_style=1), 80.0, 0.0)
    orn_b = ((bow_3d + pearls_3d) ^ outer_allow) - inner_keepout

    m_bed_b = rc.seat_bed_manifold(carcass + cap_b + orn_b) ^ rc.sp.box(-200.0, 200.0, 0.0, 210.0, 0.0, 120.0)
    qa_b = rc.verify_mw71_books_and_footpads(m_bed_b, bays, spec=spec)
    bed_b = r3b_dir / "R3B_Rococo_BED_FlatBack.stl"
    up_b = r3b_dir / "R3B_Rococo_UPRIGHT_Audit.stl"
    rc.export_pair_stls(m_bed_b, bed_b, up_b, max_tris=480_000)

    metrics_b = sess.evaluate_round(
        round_id="R3B_HighRes_V8_3DBowPearls",
        stl_path=up_b,
        bed_stl_path=bed_b,
        render_samples=32,
        allow_mirror_x=False,
    )
    metrics_b["book_fit_and_footpads"] = qa_b
    metrics_b["relief_meta"] = meta_b
    (r3b_dir / "metrics.json").write_text(json.dumps(metrics_b, indent=2), encoding="utf-8")

    # --- Compose 3-Way Blind Shuffled Tournament Sheet (R1 vs R3A vs R3B)! ---
    r1_m = json.loads((sess.round_dir("R1_V8_Frame_Fusion") / "metrics.json").read_text(encoding="utf-8"))
    tourn = sess.compose_blind_tournament(
        tag="R1_vs_R3A_vs_R3B_Tournament",
        candidates_map={
            "R1_V8_Frame_Fusion": r1_m,
            "R3A_HighRes_V8_Pure": metrics_a,
            "R3B_HighRes_V8_3DBowPearls": metrics_b,
        },
        seed=207,
        include_diff=False,
    )
    (rc.SESSION_DIR / "02_Blind_Judge" / "R1_vs_R3A_vs_R3B_info.json").write_text(
        json.dumps(tourn, indent=2), encoding="utf-8"
    )

    for tag, m, bq in [("R3A", metrics_a, qa_a), ("R3B", metrics_b, qa_b)]:
        qa = m["qa"]
        print(
            f"[{tag}] wt={qa.get('is_closed_manifold')} isl={qa.get('islands')} tris={qa.get('triangles')} "
            f"cliff={qa.get('cliff_area_pct')}% (clean={qa.get('surface_clean')}) | "
            f"Sil={m['silhouette_iou']}% | Int={m['composite_interior_score']}% | "
            f"OH>50={bq['overhang_gt50_pct']}% | foot={bq['footpad_min_depth_mm']}mm | "
            f"#22={bq['capacity_mw71_22']} #03={bq['capacity_mw71_03']} clash={len(bq['clashes'])}"
        )
    print(f"\nElapsed: {time.time() - t0:.1f}s")
    print(f"R3A audit: {metrics_a['audit_sheet']}")
    print(f"R3B audit: {metrics_b['audit_sheet']}")
    print(f"Tournament sheet: {tourn['sheet_path']}")


if __name__ == "__main__":
    main()
