#!/usr/bin/env python3
"""
AutoLab V4 — 2-View CV Truth Engine (`shield_cv_2view.py`)
==========================================================
Audits every shield STL simultaneously across TWO orthogonal views:
  1. **Front 0° Silhouette & Negative-Space Diff** (`view_axis="Y"` via `vision_diff`)
     - `silhouette_iou`, `outer_envelope_iou`, `void_match_score`, `width_profile_mae`,
       `chamfer_dist_pct`, and Red/Green/Blue/Yellow mass-diff overlay.
  2. **Side 90° Dish / Boss Curvature Profile** (`view_axis="X"`)
     - Exact 3D dome depth, boss protrusion height, rear grip/strap clearance,
       and `y(z)` curvature envelope comparison against the target museum side profile!
     - Generates a combined 3-panel 2-View Diagnostic Image:
       `[Front 0° Error Map] | [Front W(z)] | [Side 90° Dish & Boss Profile Y(z)]`
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

from cosplaydad.labs.autolab.vision_diff import (
    _render_diff_diagnostic_image,
    compare_stl_to_concept,
    extract_concept_mask,
)


def _load_font(size: int = 16) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_target_side_profile(
    height_mm: float,
    dome_z_mm: float,
    dome_x_mm: float,
    thickness_mm: float,
    boss_v_offset_mm: float,
    boss_radius_mm: float,
    boss_protrusion_mm: float,
    rear_grip_depth_mm: float = 42.0,
    radial_dome: bool = False,
    n_stations: int = 40,
) -> Dict[str, Any]:
    """
    Analytical museum-grade Side 90° Target Curvature Profile (`y_front(z)`, `y_rear(z)`),
    where `y = 0` is the outer rim front edge (`-Y` = forward convex dome/boss, `+Y` = rear straps).
    """
    z_fracs = np.linspace(0.0, 1.0, n_stations)
    zs = z_fracs * float(height_mm)
    zc = 0.5 * float(height_mm)
    rz = max(10.0, 0.5 * float(height_mm))
    vn = (zs - zc) / rz

    if radial_dome:
        # True spherical/round shield dish: entire rim sits flush at y = 0, bowing smoothly to -dome_x at center!
        y_dome_edge = np.zeros_like(vn)
        y_dome_center = -float(dome_x_mm) * np.clip(1.0 - vn * vn, 0.0, 1.0) ** 0.95
        total_bow = float(dome_x_mm)
    else:
        # Compound armor shield bow (side edge curves -dome_z, center wraps forward additional -dome_x)
        y_dome_edge = -float(dome_z_mm) * np.clip(1.0 - vn * vn, 0.0, 1.0)
        y_dome_center = -float(dome_x_mm) - float(dome_z_mm) * np.clip(1.0 - vn * vn, 0.0, 1.0)
        total_bow = float(dome_x_mm + dome_z_mm)

    # Boss bulge centered at `zc + boss_v_offset_mm`
    v_boss = zc + float(boss_v_offset_mm)
    rn = np.abs(zs - v_boss) / max(10.0, float(boss_radius_mm))
    boss_bell = np.where(rn <= 1.0, np.sqrt(np.clip(1.0 - rn * rn, 0.0, 1.0)), 0.0)
    y_front = y_dome_center - float(boss_protrusion_mm) * boss_bell

    # Rear concave lip + central strap/handle arc envelope
    grip_rn = np.abs(zs - v_boss) / max(24.0, 0.24 * float(height_mm))
    grip_arc = np.where(grip_rn <= 1.0, np.maximum(0.0, np.cos(0.5 * math.pi * np.minimum(1.0, grip_rn))) ** 0.8, 0.0)
    y_rear = y_dome_edge + float(thickness_mm) + float(rear_grip_depth_mm) * grip_arc

    # Shift so `y_front` center-rim reference aligns cleanly by min/max centroid in comparison
    return {
        "height_mm": float(height_mm),
        "dome_x_mm": float(dome_x_mm),
        "dome_z_mm": float(dome_z_mm),
        "total_dome_bow_mm": float(total_bow),
        "boss_protrusion_mm": float(boss_protrusion_mm),
        "thickness_mm": float(thickness_mm),
        "rear_grip_depth_mm": float(rear_grip_depth_mm),
        "z_mm": zs.tolist(),
        "y_front_mm": y_front.tolist(),
        "y_rear_mm": y_rear.tolist(),
    }


def extract_cad_side_profile(
    stl_path: Path,
    n_stations: int = 40,
) -> Dict[str, Any]:
    """
    Measure exact orthogonal Side 90° (`X`-axis projection) geometry directly from STL vertices!
    Front is `-Y`, Rear is `+Y`.
    """
    tm = trimesh.load_mesh(str(stl_path), force="mesh", process=False)
    v = np.asarray(tm.vertices, dtype=np.float64)
    x_min, y_min, z_min = v.min(axis=0)
    x_max, y_max, z_max = v.max(axis=0)
    h = max(1.0, z_max - z_min)
    w = max(1.0, x_max - x_min)
    xc = 0.5 * (x_min + x_max)

    # Shift so front-most rim flank near outer 10% X edge sits at y = 0 reference
    outer_mask = np.abs(v[:, 0] - xc) > (0.44 * w)
    y_rim_ref = float(np.percentile(v[outer_mask, 1], 15)) if np.any(outer_mask) else float(np.percentile(v[:, 1], 50))
    yn = v[:, 1] - y_rim_ref
    zn = v[:, 2] - z_min

    # Sample side silhouette envelope across `n_stations` vertical bands
    edges = np.linspace(0.0, h, n_stations + 1)
    zs_mid = 0.5 * (edges[:-1] + edges[1:])
    y_front = np.zeros(n_stations, dtype=np.float64)
    y_rear = np.zeros(n_stations, dtype=np.float64)
    y_dome_line = np.zeros(n_stations, dtype=np.float64)

    for i in range(n_stations):
        sel = (zn >= edges[i]) & (zn < edges[i + 1])
        if i == n_stations - 1:
            sel = (zn >= edges[i]) & (zn <= edges[i + 1])
        if not np.any(sel):
            y_front[i] = y_front[max(0, i - 1)]
            y_rear[i] = y_rear[max(0, i - 1)]
            y_dome_line[i] = y_dome_line[max(0, i - 1)]
            continue
        yi = yn[sel]
        y_front[i] = float(np.min(yi))
        y_rear[i] = float(np.max(yi))
        # Mid-flank strip (`0.18..0.32 * w` from center) captures pure dome curvature excluding boss!
        mid_sel = sel & (np.abs(v[:, 0] - xc) >= 0.22 * w) & (np.abs(v[:, 0] - xc) <= 0.36 * w)
        y_dome_line[i] = float(np.min(yn[mid_sel])) if np.any(mid_sel) else float(np.percentile(yi, 25))

    # Measure key 3D curvature metrics!
    total_depth_y = float(y_max - y_min)
    # Dish/dome bow from outer edge (0) to mid-flank extrapolated apex (~1.32x mid-flank bow)
    dome_bow_mid = abs(float(np.min(y_dome_line)))
    # Overall center peak ahead of rim reference minus extrapolated dome apex ~ boss protrusion!
    front_peak = abs(float(np.min(y_front)))
    # Direct boss measurement: look at front-most vertex vs mid-shoulder ridge right outside boss radius
    z_peak = float(zn[np.argmin(yn)])
    shoulder_sel = (np.abs(zn - z_peak) < 0.08 * h) & (np.abs(v[:, 0] - xc) > 0.20 * w) & (np.abs(v[:, 0] - xc) < 0.28 * w)
    y_around_boss = float(np.min(yn[shoulder_sel])) if np.any(shoulder_sel) else float(np.min(y_dome_line))
    boss_prot = max(0.0, y_around_boss - float(np.min(y_front)))
    dome_bow_est = max(0.0, -y_around_boss)
    rear_span = max(0.0, float(np.max(y_rear)))

    return {
        "height_mm": round(h, 1),
        "width_mm": round(w, 1),
        "total_depth_y_mm": round(total_depth_y, 1),
        "depth_to_height_pct": round(100.0 * total_depth_y / h, 1),
        "dome_bow_est_mm": round(dome_bow_est, 1),
        "boss_protrusion_mm": round(boss_prot, 1),
        "rear_grip_reach_mm": round(rear_span, 1),
        "boss_z_frac": round(z_peak / h, 3),
        "y_rim_ref_shift": round(y_rim_ref, 2),
        "z_mm": zs_mid.tolist(),
        "y_front_mm": y_front.tolist(),
        "y_rear_mm": y_rear.tolist(),
        "y_dome_mm": y_dome_line.tolist(),
    }


def compare_shield_2view(
    stl_path: Path,
    concept_img_path: Path,
    target_side_spec: Dict[str, Any],
    clay_render_path: Optional[Path] = None,
    out_diff_img: Optional[Path] = None,
    title: str = "",
) -> Dict[str, Any]:
    """
    Execute full 2-View CV Audit (Front 0° Silhouette + Side 90° Dish/Boss Profile)
    and render a crisp combined 3-panel diagnostic image.
    """
    stl_path = Path(stl_path)
    tmp_front_diff = Path(out_diff_img).with_name(f"{Path(out_diff_img).stem}_tmpfront.png") if out_diff_img else None
    front = compare_stl_to_concept(
        stl_path,
        concept_img_path,
        flip_v=False,
        clay_render_path=clay_render_path,
        out_diff_img=tmp_front_diff,
        title=title,
        view_axis="Y",
        allow_mirror_x=True,
    )

    # Extract Side 90° actual vs target normalized vertically `[0..1]` & aligned on rim `y=0`
    cad_s = extract_cad_side_profile(stl_path, n_stations=40)
    tgt_s = target_side_spec

    cf = np.asarray(cad_s["y_front_mm"], dtype=np.float64)
    cr = np.asarray(cad_s["y_rear_mm"], dtype=np.float64)
    tf = np.asarray(tgt_s["y_front_mm"], dtype=np.float64)
    tr = np.asarray(tgt_s["y_rear_mm"], dtype=np.float64)

    # Compute exact Side 90° 2D Silhouette IoU in `(y, z)` cross-section space!
    y_lo = float(min(cf.min(), tf.min())) - 12.0
    y_hi = float(max(cr.max(), tr.max())) + 12.0
    sw, sh = 240, 400
    y_grid = np.linspace(y_lo, y_hi, sw)
    t_mask = np.zeros((sh, sw), dtype=bool)
    c_mask = np.zeros((sh, sw), dtype=bool)
    rows_z = np.linspace(0, sh - 1, 40)
    tf_i = np.interp(np.arange(sh), rows_z, tf)
    tr_i = np.interp(np.arange(sh), rows_z, tr)
    cf_i = np.interp(np.arange(sh), rows_z, cf)
    cr_i = np.interp(np.arange(sh), rows_z, cr)
    for r in range(sh):
        t_mask[r, :] = (y_grid >= tf_i[r]) & (y_grid <= tr_i[r])
        c_mask[r, :] = (y_grid >= cf_i[r]) & (y_grid <= cr_i[r])

    side_iou = 100.0 * float((t_mask & c_mask).sum()) / max(1.0, float((t_mask | c_mask).sum()))
    front_mae_mm = float(np.mean(np.abs(cf - tf)))
    rear_mae_mm = float(np.mean(np.abs(cr - tr)))
    boss_err_mm = float(cad_s["boss_protrusion_mm"] - tgt_s["boss_protrusion_mm"])
    dish_err_mm = float(cad_s["dome_bow_est_mm"] - tgt_s["total_dome_bow_mm"])
    side_cv = max(0.0, min(100.0, 0.55 * side_iou + 0.25 * max(0.0, 100.0 - front_mae_mm * 3.0) + 0.20 * max(0.0, 100.0 - abs(boss_err_mm) * 2.5)))

    composite_2view = round(0.72 * float(front["composite_cv_score"]) + 0.28 * side_cv, 2)

    result = {
        **front,
        "side_90": {
            "side_profile_iou": round(side_iou, 2),
            "side_cv_score": round(side_cv, 2),
            "front_curve_mae_mm": round(front_mae_mm, 1),
            "rear_curve_mae_mm": round(rear_mae_mm, 1),
            "boss_err_mm": round(boss_err_mm, 1),
            "dish_err_mm": round(dish_err_mm, 1),
            "cad_metrics": {k: v for k, v in cad_s.items() if not k.endswith("_mm")},
            "target_total_bow_mm": round(float(tgt_s["total_dome_bow_mm"]), 1),
            "target_boss_prot_mm": round(float(tgt_s["boss_protrusion_mm"]), 1),
            "cad_total_depth_mm": cad_s["total_depth_y_mm"],
            "cad_dome_bow_mm": cad_s["dome_bow_est_mm"],
            "cad_boss_prot_mm": cad_s["boss_protrusion_mm"],
            "cad_rear_reach_mm": cad_s["rear_grip_reach_mm"],
        },
        "composite_2view_cv_score": composite_2view,
    }

    # Compose combined 3-panel 2-View Diagnostic Image!
    if out_diff_img is not None and tmp_front_diff is not None and tmp_front_diff.is_file():
        f_img = Image.open(tmp_front_diff).convert("RGB")
        fw, fh = f_img.size  # ~900 x 820
        side_pw = 410
        canvas = Image.new("RGB", (fw + side_pw, fh), (14, 17, 23))
        canvas.paste(f_img, (0, 0))
        draw = ImageDraw.Draw(canvas)
        f_hdr = _load_font(16)
        f_sm = _load_font(12)

        # Right panel: Side 90° Dish/Boss Curvature Plot!
        x0 = fw + 14
        x1 = fw + side_pw - 18
        y0 = 58
        y1 = fh - 48
        draw.line([(fw, 54), (fw, fh - 46)], fill=(65, 76, 98), width=2)
        draw.text((x0, 10), "SIDE 90° DISH / BOSS PROFILE", fill=(248, 224, 156), font=f_hdr)
        draw.text(
            (x0, 32),
            f"Side-IoU: {side_iou:.1f}% | Bow: {cad_s['dome_bow_est_mm']:.0f}mm | Boss: {cad_s['boss_protrusion_mm']:.0f}mm",
            fill=(165, 220, 255),
            font=f_sm,
        )
        draw.rectangle([x0, y0, x1, y1], fill=(18, 22, 30), outline=(55, 65, 82), width=1)

        def map_x(ym: float) -> int:
            frac = (ym - y_lo) / max(1e-3, y_hi - y_lo)
            return x0 + 18 + int(round(frac * (x1 - x0 - 36)))

        def map_y(zf_idx: float) -> int:
            return y1 - 24 - int(round(zf_idx * (y1 - y0 - 48)))

        # Zero rim reference vertical dashed line
        x_zero = map_x(0.0)
        draw.line([(x_zero, y0 + 16), (x_zero, y1 - 16)], fill=(95, 105, 120), width=1)
        draw.text((x_zero - 20, y0 + 4), "RIM y=0", fill=(155, 165, 182), font=f_sm)
        draw.text((x0 + 8, y1 - 18), "<- FRONT (-Y)", fill=(120, 220, 255), font=f_sm)
        draw.text((x1 - 92, y1 - 18), "REAR (+Y) ->", fill=(255, 190, 110), font=f_sm)

        # Draw target shaded silhouette polygon
        zs_f = np.linspace(0.0, 1.0, len(tf))
        t_poly = [(map_x(tf[i]), map_y(zs_f[i])) for i in range(len(tf))] + [(map_x(tr[i]), map_y(zs_f[i])) for i in range(len(tr) - 1, -1, -1)]
        c_poly = [(map_x(cf[i]), map_y(zs_f[i])) for i in range(len(cf))] + [(map_x(cr[i]), map_y(zs_f[i])) for i in range(len(cr) - 1, -1, -1)]
        # Semi-transparent fill via overlay
        ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.polygon(t_poly, fill=(245, 225, 145, 42), outline=(245, 225, 145, 235))
        od.polygon(c_poly, fill=(65, 215, 245, 58), outline=(65, 225, 255, 255))
        canvas = Image.alpha_composite(canvas.convert("RGBA"), ov).convert("RGB")
        draw = ImageDraw.Draw(canvas)
        # Bold outline strokes
        draw.line([(map_x(tf[i]), map_y(zs_f[i])) for i in range(len(tf))], fill=(245, 225, 145), width=2)
        draw.line([(map_x(tr[i]), map_y(zs_f[i])) for i in range(len(tr))], fill=(245, 225, 145), width=2)
        draw.line([(map_x(cf[i]), map_y(zs_f[i])) for i in range(len(cf))], fill=(65, 225, 255), width=3)
        draw.line([(map_x(cr[i]), map_y(zs_f[i])) for i in range(len(cr))], fill=(255, 175, 80), width=3)

        # Bottom summary strip on right panel
        draw.text(
            (x0, fh - 34),
            f"Gold=Target | Cyan=CAD Front | Amber=CAD Rear | Depth={cad_s['total_depth_y_mm']:.0f}mm",
            fill=(205, 215, 230),
            font=f_sm,
        )
        out_diff_img = Path(out_diff_img)
        out_diff_img.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_diff_img, quality=92)
        result["diff_image"] = str(out_diff_img)
        tmp_front_diff.unlink(missing_ok=True)
    return result
