#!/usr/bin/env python3
"""
Round 4 — Clean Seamless Sculptural Hybrid (`R4_V8_Refined3DBow`):
  - Exact R3A 1080px high-contrast detrended V8 frame relief bumped to 8.0 mm depth
    (Energy ~0.78x matching concept boldness!) with zero double-stacked pearl clutter
  - Refined tucked plump 3D satin center bow ONLY (softer seamless perimeter feather,
    deeper natural loop shadows, zero seam against rocaille shell crest or draped swags!)
  - Composes clean 3-way randomized blind tournament: R1 vs R3A vs R4!
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import manifold3d as m3d
import numpy as np

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import build_r3_master as r3  # noqa: E402
import rococo_common as rc  # noqa: E402
import shelf_primitives as sp  # noqa: E402
from cosplaydad.labs.autolab import AutoLabSession  # noqa: E402


def build_refined_3d_center_bow(frame_z: float = 34.0, y_knot: float = 154.6) -> m3d.Manifold:
    """
    Seamlessly tucked plump 3D satin center knot + twin folded loops matching the concept photo:
      - Lower z0 (+0.55 mm above frame_z) eliminates outer loop floating seam!
      - Softer pillowy outer corners + natural slight upward cant (+1.8 deg) + 3 vertical knot gathers
      - Strictly <= 40 deg underside drafts (0.0% overhang penalty!)
    """
    parts = []
    z0 = frame_z + 0.55

    # 1. Center gathered satin wrap knot (~9.4 mm wide x 9.8 mm tall)
    nu, nv = 28, 28
    kw, kh = 9.4, 9.8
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
            ef = (max(0.0, 1.0 - abs(su) ** 3.0) ** 0.38) * (max(0.0, 1.0 - abs(sv) ** 3.0) ** 0.36)
            gather = 0.65 * math.cos(su * math.pi * 2.0) * (0.55 + 0.45 * (1.0 - sv * sv))
            z = z0 + (2.3 + 7.4 * ef) + gather * ef
            top[i, j] = (x, y, z)
            bot[i, j] = (0.44 * kw * su, y_knot + 0.44 * kh * sv, frame_z - 1.8)
    parts.append(sp._closed_grid_manifold(top, bot))

    # 2. Plump folded satin loops tucked organically into the rocaille shell & shoulder swags!
    nu, nv = 46, 36
    x_in, x_out = 2.9, 21.8
    for sx in (1.0, -1.0):
        top = np.zeros((nu + 1, nv + 1, 3))
        bot = np.zeros((nu + 1, nv + 1, 3))
        for i in range(nu + 1):
            u = i / nu
            y_mid = y_knot + 0.5 + 2.1 * math.sin(u * math.radians(100.0)) - 0.65 * (u ** 3)
            flare = 0.43 + 0.63 * math.sin((u ** 0.64) * math.radians(108.0))
            end_r = max(0.0, 1.0 - max(0.0, (u - 0.80) / 0.20) ** 2.4) ** 0.38
            half_h = 8.4 * flare * end_r
            x_raw = x_in + (x_out - x_in) * (0.12 * u + 0.88 * math.sin(u * math.radians(90.0)))
            for j in range(nv + 1):
                sv = 2.0 * (j / nv) - 1.0
                c_pull = 1.0 - 0.14 * (abs(sv) ** 2.4) * (u ** 1.3)
                x = x_in + (x_raw - x_in) * c_pull
                y = y_mid + sv * half_h

                rim_tb = math.exp(-((abs(sv) - 0.70) / 0.30) ** 2)
                rim_end = math.exp(-((u - 0.84) / 0.18) ** 2) * (1.0 - 0.12 * (abs(sv) ** 4))
                rim_h = max(rim_tb, rim_end * 0.92) * (0.45 + 0.55 * math.sin((u ** 0.50) * math.radians(168.0)))
                # Rich deep shadow fold cavity inside outer satin loop
                pocket = math.exp(-((abs(sv) / 0.39) ** 2.3)) * math.exp(-(((u - 0.63) / 0.27) ** 2))
                pleats = (
                    0.96
                    * math.cos(sv * math.pi * 2.3)
                    * math.sin(min(1.0, u / 0.76) * math.pi)
                    * ((1.0 - 0.60 * u) ** 0.85)
                )
                # Softer smooth edge roll-off so loop tucks invisibly into crown behind it!
                edge_roll = (max(0.0, 1.0 - abs(sv) ** 6.0) ** 0.32) * (max(0.0, 1.0 - max(0.0, (u - 0.86) / 0.14) ** 2.0) ** 0.35)
                z_core = z0 + (2.0 + 5.8 * rim_h - 4.4 * pocket) + pleats
                z = max(frame_z + 0.6, z0 + (z_core - z0) * (0.38 + 0.62 * edge_roll))

                # Draft base slightly narrower for zero-overhang seating!
                xb = x_in * 0.84 + (x - x_in * 0.84) * 0.82
                yb = y_mid + sv * half_h * 0.76
                top[i, j] = (sx * x, y, z)
                bot[i, j] = (sx * xb, yb, frame_z - 1.8)
        parts.append(sp._closed_grid_manifold(top, bot))

    return sp.batch_union(parts)


def main() -> None:
    t0 = time.time()
    # Clean beadboard planks + subtly thicker 0.90 mm side chamfer for crisp 3/4 polish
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

    r4_dir = sess.round_dir("R4_V8_Refined3DBow")
    cap, meta = r3._make_clean_highres_v8_cap(
        safe_outer, inner_poly, r4_dir, spec=spec,
        relief_depth_mm=8.0,
        bow_boost_mm=2.2,
        apron_boost=0.48,
        waist_boost=0.30,
        detail_boost_mm=2.15,
        quiet_bow_center=0.62,
        gh_target=900,
        smooth_sigma_px=0.55,
    )
    bow_3d = build_refined_3d_center_bow(frame_z=spec.frame_z, y_knot=154.6)
    inner_keepout = sp.extrude_geom(inner_poly.buffer(0.15, join_style=1), 80.0, spec.frame_z - 5.0)
    outer_allow = sp.extrude_geom(safe_outer.buffer(1.3, join_style=1), 80.0, 0.0)
    bow_clean = (bow_3d ^ outer_allow) - inner_keepout

    m_bed = rc.seat_bed_manifold(carcass + cap + bow_clean) ^ sp.box(-200.0, 200.0, 0.0, 210.0, 0.0, 120.0)
    book_qa = rc.verify_mw71_books_and_footpads(m_bed, bays, spec=spec)

    bed_stl = r4_dir / "R4_Rococo_BED_FlatBack.stl"
    up_stl = r4_dir / "R4_Rococo_UPRIGHT_Audit.stl"
    rc.export_pair_stls(m_bed, bed_stl, up_stl, max_tris=480_000)

    metrics = sess.evaluate_round(
        round_id="R4_V8_Refined3DBow",
        stl_path=up_stl,
        bed_stl_path=bed_stl,
        render_samples=36,
        allow_mirror_x=False,
    )
    metrics["book_fit_and_footpads"] = book_qa
    metrics["relief_meta"] = meta
    (r4_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Compose 3-way randomized blind tournament sheet: R1 vs R3A vs R4!
    r1_m = json.loads((sess.round_dir("R1_V8_Frame_Fusion") / "metrics.json").read_text(encoding="utf-8"))
    r3a_m = json.loads((sess.round_dir("R3A_HighRes_V8_Pure") / "metrics.json").read_text(encoding="utf-8"))
    tourn = sess.compose_blind_tournament(
        tag="Final_R1_vs_R3A_vs_R4_Tournament",
        candidates_map={
            "R1_V8_Frame_Fusion": r1_m,
            "R3A_HighRes_V8_Pure": r3a_m,
            "R4_V8_Refined3DBow": metrics,
        },
        seed=313,
        include_diff=False,
    )
    (rc.SESSION_DIR / "02_Blind_Judge" / "Final_R1_vs_R3A_vs_R4_info.json").write_text(
        json.dumps(tourn, indent=2), encoding="utf-8"
    )

    qa = metrics["qa"]
    print(
        f"[R4] wt={qa.get('is_closed_manifold')} isl={qa.get('islands')} tris={qa.get('triangles')} "
        f"cliff={qa.get('cliff_area_pct')}% (clean={qa.get('surface_clean')}) | "
        f"Sil={metrics['silhouette_iou']}% | Int={metrics['composite_interior_score']}% | "
        f"OH>50={book_qa['overhang_gt50_pct']}% | foot={book_qa['footpad_min_depth_mm']}mm | "
        f"#22={book_qa['capacity_mw71_22']} #03={book_qa['capacity_mw71_03']} clash={len(book_qa['clashes'])}"
    )
    print(f"Elapsed: {time.time() - t0:.1f}s")
    print(f"R4 audit: {metrics['audit_sheet']}")
    print(f"R4 diff int: {metrics['diff_interior']}")
    print(f"Final 3-way blind sheet: {tourn['sheet_path']}")


if __name__ == "__main__":
    main()
