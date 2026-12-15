#!/usr/bin/env python3
"""
`@CosplayDad3D` MW_101 Honkai: Star Rail — Wave 1 Batch 1 (`C001`–`C012`)
========================================================================
Zero-Tripo, Museum-Grade Parametric 3D Cosplay Accessory Kits:
  - C001 Castorice   (Amphoreus)
  - C002 The Herta   (Genius Society)
  - C003 Phainon     (Amphoreus)
  - C004 Aventurine  (Ten Stonehearts — Penacony)
  - C005 Sunday      (Penacony — Harmony)
  - C006 Robin       (Penacony — Harmony)
  - C007 Feixiao     (Xianzhou Yaoqing)
  - C008 Aglaea      (Amphoreus)
  - C009 Anaxa       (Amphoreus)
  - C010 Kafka       (Stellaron Hunters)
  - C011 Acheron     (Galaxy Ranger)
  - C012 Firefly     (Stellaron Hunters)

Every kit builds 4 bespoke character-accurate Hero STLs (`H01`..`H04` / `H01B`),
5–6 deduplicated modular hardware STLs (`P01`..`P06`) with genuine zero-support
hidden rear cosplay mounts, strict `0/0/0/0` watertight 2-manifold QA (`G1`–`G6`),
CLI-verified native Bambu Studio multi-plate `.3mf`, and Blender 5.2 studio proofs.
"""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
from pathlib import Path
from typing import Any

import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    _beveled_bar_2d,
    _beveled_frame_from_poly,
    _beveled_polygon_prism,
    _faceted_radial_spike,
    _make_clean_underside_bridge,
    build_curved_laurel_crown,
    build_floating_halo_rig,
    build_halo_headband_mount_clip,
    build_laurel_leaf_blade,
)
from cosplay_series_engine import (
    audit_series_distinctness,
    get_series_root,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _bd_to_manifold,
    _beveled_poly as _shared_beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _hex_bolt_boss,
)
from genshin_hardware_primitives import (
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    build_click_in_collar_pinch_clip,
    clip_flat_back,
    make_beveled_frame_ring,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    mirror_x_union,
    union_all,
)
from mw99_hero_sculpt_engine import (
    add_flat_brooch_rig_mm,
    apply_mw99_dome_wrap,
    build_closed_ring_ribbon_mm,
    build_sculpted_ribbon_mm,
    clip_flat_back_mm,
    make_beveled_diamond_bezel_mm,
    make_domed_bead_mm,
    make_faceted_diamond_gem_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    mirror_loop_L_to_R,
    mirror_x,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)
from mw100_motifs import (
    motif_collar_tip_spear,
    motif_cord_aglet,
    motif_pendant_drop,
)


# ---------------------------------------------------------------------------
# Shared Geometric Helpers (Zero-Collision Local Utilities)
# ---------------------------------------------------------------------------
def _ccw(pts) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return arr[::-1].copy() if area2 < 0.0 else arr.copy()


def _sym_poly_from_right(pts_right: list[tuple[float, float]]) -> np.ndarray:
    r = [(float(x), float(y)) for x, y in pts_right]
    l = [(-x, y) for x, y in reversed(r) if abs(x) > 1e-5]
    return _ccw(np.asarray(r + l, dtype=np.float64))


def _circle_ring(r_in: float, r_out: float, n: int = 96, cx: float = 0.0, cy: float = 0.0):
    a = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    return (
        np.column_stack([cx + r_in * ca, cy + r_in * sa]),
        np.column_stack([cx + r_out * ca, cy + r_out * sa]),
    )


def _rot_pts(pts: np.ndarray, deg: float, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    x = pts[:, 0] - cx
    y = pts[:, 1] - cy
    return np.column_stack([cx + c * x - s * y, cy + s * x + c * y])


def _offset_inward(pts_ccw: np.ndarray, inset: float) -> np.ndarray:
    pts = _ccw(pts_ccw)
    n = len(pts)
    out = np.zeros_like(pts)
    for i in range(n):
        p0, p1, p2 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
        e1, e2 = p1 - p0, p2 - p1
        e1 /= max(float(np.hypot(e1[0], e1[1])), 1e-9)
        e2 /= max(float(np.hypot(e2[0], e2[1])), 1e-9)
        n1 = np.array([-e1[1], e1[0]])
        n2 = np.array([-e2[1], e2[0]])
        bis = n1 + n2
        bl = float(np.hypot(bis[0], bis[1]))
        if bl < 1e-6:
            bis, sc = n1, inset
        else:
            bis /= bl
            sc = min(inset / max(float(np.dot(bis, n1)), 0.35), 2.2 * inset)
        out[i] = p1 + sc * bis
    return out


def _subdiv_poly(pts: np.ndarray, max_edge: float = 2.4) -> np.ndarray:
    arr = _ccw(pts)
    out = []
    n = len(arr)
    for i in range(n):
        p0, p1 = arr[i], arr[(i + 1) % n]
        d = float(np.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        k_n = max(1, int(math.ceil(d / max(max_edge, 0.25))))
        for k in range(k_n):
            t = k / float(k_n)
            out.append(p0 * (1.0 - t) + p1 * t)
    return np.asarray(out, dtype=np.float64)


def _ribbon_lr_perp(center_pts, half_widths, n_out: int = 24) -> tuple[np.ndarray, np.ndarray]:
    """Strictly non-crossing perpendicular L/R rails from a smooth C^2 centerline & half-width profile."""
    from scipy.interpolate import CubicSpline
    c = np.asarray(center_pts, dtype=np.float64)
    hw = np.asarray(half_widths, dtype=np.float64)
    ds = np.hypot(np.diff(c[:, 0]), np.diff(c[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(ds)])
    s /= max(float(s[-1]), 1e-9)
    cs_x = CubicSpline(s, c[:, 0], bc_type="natural")
    cs_y = CubicSpline(s, c[:, 1], bc_type="natural")
    cs_w = CubicSpline(s, hw, bc_type="natural")
    ts = np.linspace(0.0, 1.0, n_out)
    px, py = cs_x(ts), cs_y(ts)
    tx, ty = cs_x(ts, 1), cs_y(ts, 1)
    tl = np.maximum(np.hypot(tx, ty), 1e-9)
    nx, ny = -ty / tl, tx / tl
    w = np.maximum(cs_w(ts), 0.7)
    return np.column_stack([px + w * nx, py + w * ny]), np.column_stack([px - w * nx, py - w * ny])


def _beveled_plaque(
    outer_ccw: np.ndarray,
    z_thick: float = 5.4,
    bevel: float = 1.1,
    recess_inset: float | None = None,
    z_recess: float | None = None,
    name: str = "plaque",
) -> mf.Manifold:
    """Zero-SI Clipper2 / build123d beveled plaque (no subdivided-corner bow-ties, no concave centroid fans!)."""
    outer = _ccw(outer_ccw)
    b = max(0.20, min(float(bevel), 0.40 * float(z_thick)))
    # Deduplicate collinear subdivided vertices so inward offsets & bevels stay 100% bow-tie-free!
    cs0 = mf.CrossSection([outer.tolist()]).simplify(0.05)
    polys = cs0.to_polygons()
    simp = _ccw(np.asarray(polys[0], dtype=np.float64)) if (polys and len(polys[0]) >= 3) else outer

    # Build clean outer solid: build123d true chamfer when simple polygon (< 28 verts) else Clipper2 stepped bevel
    m = None
    if len(simp) <= 28:
        try:
            import build123d as _bd
            with _bd.BuildPart() as _bp:
                with _bd.BuildSketch(_bd.Plane.XY):
                    _bd.Polygon(*[(float(p[0]), float(p[1])) for p in simp], align=None)
                _bd.extrude(amount=float(z_thick))
                _te = _bp.edges().filter_by(lambda e: abs(e.center().Z - float(z_thick)) < 1e-3)
                _bd.chamfer(_te, length=min(b, 0.38 * float(z_thick)))
            m = _bd_to_manifold(_bp.part, tol=0.04, ang_tol=0.15, name=name)
        except Exception:
            m = None
    if m is None:
        m = _shared_beveled_poly(simp, z_thick=z_thick, bevel=b, z_base=0.0, bot_bevel=0.0, name=name)

    if recess_inset is not None and z_recess is not None and float(z_recess) < float(z_thick) - 0.15:
        cs_in = cs0.offset(-float(recess_inset), mf.JoinType.Round)
        if float(cs_in.area()) > 1.0:
            cut_h = float(z_thick) - float(z_recess) + 1.5
            rec_cut = cs_in.extrude(cut_h).translate([0.0, 0.0, float(z_recess)])
            m = m - rec_cut
    m = clip_flat_back(m, z_min=0.0)
    # Preserve exact X=0 symmetry if outer contour is symmetric (prevents OCCT asymmetric diagonal warp drift!)
    if abs(float(simp[:, 0].min()) + float(simp[:, 0].max())) < 0.05:
        bb = m.bounding_box()
        pad = max(abs(bb[0]), abs(bb[3]), abs(bb[1]), abs(bb[4]), abs(bb[5]), 60.0) + 30.0
        half_r = m ^ mf.Manifold.cube([pad, 2.0 * pad, pad], center=False).translate([0.0, -pad, -1.0])
        m = half_r + half_r.mirror([1.0, 0.0, 0.0])
    return m


def _spade_poly(rx: float, ry: float, cy: float = 0.0) -> np.ndarray:
    pts_r = [
        (0.0, cy + 1.00 * ry),
        (0.26 * rx, cy + 0.62 * ry),
        (0.76 * rx, cy + 0.24 * ry),
        (1.00 * rx, cy - 0.14 * ry),
        (0.88 * rx, cy - 0.48 * ry),
        (0.52 * rx, cy - 0.58 * ry),
        (0.22 * rx, cy - 0.44 * ry),
        (0.16 * rx, cy - 0.68 * ry),
        (0.42 * rx, cy - 0.96 * ry),
        (0.0, cy - 1.00 * ry),
    ]
    return _sym_poly_from_right(pts_r)


def _make_chain_link_beveled(
    length_mm: float = 34.0,
    width_mm: float = 18.0,
    ring_w: float = 3.8,
    z_thick: float = 5.0,
    shape: str = "diamond_oval",
) -> mf.Manifold:
    hl, hw = 0.5 * length_mm, 0.5 * width_mm
    if shape == "diamond":
        outer = _ccw(np.array([[0.0, hl], [-hw, 0.0], [0.0, -hl], [hw, 0.0]], dtype=np.float64))
    elif shape == "oct":
        outer = _ccw(np.array([
            [-0.48 * hw, hl], [0.48 * hw, hl], [hw, 0.48 * hl], [hw, -0.48 * hl],
            [0.48 * hw, -hl], [-0.48 * hw, -hl], [-hw, -0.48 * hl], [-hw, 0.48 * hl],
        ], dtype=np.float64))
    else:
        a = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
        outer = _ccw(np.column_stack([
            hw * np.cos(a) * (1.0 - 0.12 * np.abs(np.sin(a))),
            hl * np.sin(a) * (1.0 + 0.08 * np.abs(np.sin(a))),
        ]))
    cs_o = mf.CrossSection([outer.tolist()])
    cs_i = cs_o.offset(-float(ring_w), mf.JoinType.Round)
    cs_ring = cs_o - cs_i
    b = min(0.85, 0.36 * z_thick)
    m = cs_ring.extrude(z_thick - b)
    for k in range(1, 4):
        cs_k = cs_ring.offset(-b * k / 3.0, mf.JoinType.Round)
        if float(cs_k.area()) > 0.2:
            m = m + cs_k.extrude(b / 3.0 + 0.08).translate([0.0, 0.0, z_thick - b + b * (k - 1) / 3.0 - 0.08])
    pip_r = make_domed_bead_mm(hw - 0.5 * ring_w, 0.0, 1.5, 2.2, z_base=1.0, z_foot=z_thick - 0.5, z_peak=z_thick + 0.7, n_ang=16, n_rad=5)
    pip_v = make_domed_bead_mm(0.0, hl - 0.5 * ring_w, 1.4, 1.8, z_base=1.0, z_foot=z_thick - 0.5, z_peak=z_thick + 0.65, n_ang=16, n_rad=5)
    return clip_flat_back(m + mirror_x_union(pip_r) + pip_v + pip_v.mirror([0.0, 1.0, 0.0]), z_min=0.0)


def _make_faceted_stud(
    dia_mm: float = 20.0,
    z_thick: float = 5.2,
    style: str = "star4",
    mount: str = "stitch",
) -> mf.Manifold:
    r = 0.5 * dia_mm
    parts: list[mf.Manifold] = []
    if style == "star4":
        outer = _subdiv_poly(_sym_poly_from_right([
            (0.0, 1.05 * r), (0.36 * r, 0.36 * r), (1.05 * r, 0.0), (0.36 * r, -0.36 * r), (0.0, -1.05 * r)
        ]), max_edge=2.0)
        parts.append(_beveled_plaque(outer, z_thick=z_thick - 0.5, bevel=1.2, name="stud_st4"))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.42 * r, 0.42 * r, z_base=1.8, z_girdle=z_thick - 0.4, z_apex=z_thick + 1.3))
        for deg in (0.0, 90.0, 180.0, 270.0):
            rad = math.radians(deg)
            parts.append(make_domed_bead_mm(0.62 * r * math.cos(rad), 0.62 * r * math.sin(rad), 1.3, 1.3, z_base=1.8, z_foot=z_thick - 0.7, z_peak=z_thick + 0.45, n_ang=14, n_rad=5))
    elif style == "cathedral_thorn":
        # Sunday's Gothic cathedral pointed-octagon diamond coat button (thorn points + central Harmony eye-diamond!)
        outer = _subdiv_poly(_sym_poly_from_right([
            (0.0, 1.16 * r), (0.68 * r, 0.72 * r), (1.08 * r, 0.0), (0.68 * r, -0.72 * r), (0.0, -1.16 * r),
        ]), max_edge=1.8)
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.1, recess_inset=2.2, z_recess=z_thick - 1.0, name="stud_cath"))
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 0.72 * r, 0.84 * r, 0.84 * r, 2.2, 2.2, z_base=1.8, z_skirt=z_thick - 0.5, z_valley=z_thick + 0.2, z_apex=z_thick + 1.5))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.26 * r, 0.38 * r, z_base=2.2, z_girdle=z_thick + 0.4, z_apex=z_thick + 1.8))
        for deg in (45.0, 135.0, 225.0, 315.0):
            rad = math.radians(deg)
            parts.append(make_domed_bead_mm(0.62 * r * math.cos(rad), 0.62 * r * math.sin(rad), 1.25, 1.25, z_base=2.0, z_foot=z_thick - 0.5, z_peak=z_thick + 0.55, n_ang=14, n_rad=5))
    elif style == "alchemy_compass":
        # Anaxa's octagonal astrolabe compass lapel stud (concentric degree ring + 4 cardinal needle pointers!)
        a8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
        outer = _subdiv_poly(np.column_stack([1.06 * r * np.cos(a8), 1.06 * r * np.sin(a8)]), max_edge=1.8)
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.0, recess_inset=2.0, z_recess=z_thick - 1.1, name="stud_alch"))
        r_in, r_out = _circle_ring(0.50 * r, 0.72 * r, n=40)
        parts.append(build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(z_thick - 1.2, z_thick + 1.0, 0.50, 0.65, 0.50), n_u=14, z_base=1.8))
        parts.append(make_radial_star_mm(0.0, 0.0, 4, 0.88 * r, 0.88 * r, 0.30 * r, z_base=1.8, z_skirt=z_thick - 0.5, z_valley=z_thick + 0.2, z_apex=z_thick + 1.5, phase_deg=45.0))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.24 * r, 0.24 * r, z_base=2.2, z_foot=z_thick + 0.3, z_peak=z_thick + 1.6, n_ang=18, n_rad=6))
    elif style == "star8":
        parts.append(make_radial_star_mm(0.0, 0.0, 8, 1.04 * r, 0.78 * r, 0.44 * r, z_base=0.0, z_skirt=2.4, z_valley=z_thick - 0.4, z_apex=z_thick + 1.4, name="stud_st8"))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.28 * r, 0.28 * r, z_base=2.0, z_foot=z_thick, z_peak=z_thick + 1.6, n_ang=22, n_rad=7))
    elif style == "spade":
        outer = _subdiv_poly(_spade_poly(0.95 * r, 1.08 * r), max_edge=1.8)
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.15, name="stud_spade"))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.06 * r, 0.36 * r, 0.44 * r, z_base=2.0, z_girdle=z_thick - 0.2, z_apex=z_thick + 1.3))
        parts.append(make_domed_bead_mm(0.0, -0.78 * r, 1.4, 1.4, z_base=1.8, z_foot=z_thick - 0.4, z_peak=z_thick + 0.5, n_ang=14, n_rad=5))
    elif style == "flower4":
        a = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
        rad = r * (0.52 + 0.48 * np.power(np.abs(np.sin(2.0 * a)), 0.62))
        outer = _ccw(np.column_stack([rad * np.cos(a), rad * np.sin(a)]))
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.0, name="stud_fl4"))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.36 * r, 0.36 * r, z_base=2.0, z_girdle=z_thick - 0.2, z_apex=z_thick + 1.3))
    elif style == "solar_spear":
        outer = _subdiv_poly(_sym_poly_from_right([
            (0.0, 1.35 * r), (0.38 * r, 0.42 * r), (0.86 * r, 0.0), (0.38 * r, -0.42 * r), (0.0, -1.35 * r)
        ]), max_edge=1.8)
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.1, name="stud_spear"))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.36 * r, 0.62 * r, z_base=2.0, z_girdle=z_thick - 0.2, z_apex=z_thick + 1.4))
        parts.append(make_domed_bead_mm(0.0, 0.85 * r, 1.3, 1.3, z_base=1.8, z_foot=z_thick - 0.4, z_peak=z_thick + 0.55, n_ang=14, n_rad=5))
        parts.append(make_domed_bead_mm(0.0, -0.85 * r, 1.3, 1.3, z_base=1.8, z_foot=z_thick - 0.4, z_peak=z_thick + 0.55, n_ang=14, n_rad=5))
    elif style == "hourglass":
        outer = _subdiv_poly(_sym_poly_from_right([
            (0.0, 1.22 * r), (0.76 * r, 0.42 * r), (0.40 * r, 0.0), (0.76 * r, -0.42 * r), (0.0, -1.22 * r)
        ]), max_edge=1.8)
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.0, name="stud_hg"))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.38 * r, 0.28 * r, 0.38 * r, z_base=2.0, z_girdle=z_thick - 0.2, z_apex=z_thick + 1.2))
        parts.append(make_faceted_diamond_gem_mm(0.0, -0.38 * r, 0.28 * r, 0.38 * r, z_base=2.0, z_girdle=z_thick - 0.2, z_apex=z_thick + 1.2))
        parts.append(make_domed_bead_mm(0.0, 0.0, 1.5, 1.5, z_base=2.0, z_foot=z_thick - 0.3, z_peak=z_thick + 0.8, n_ang=16, n_rad=5))
    else:
        a = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
        outer = _ccw(np.column_stack([r * np.cos(a), r * np.sin(a)]))
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.35, recess_inset=2.8, z_recess=z_thick - 1.2, name="stud_btn"))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.42 * r, 0.48 * r, z_base=2.0, z_girdle=z_thick - 0.3, z_apex=z_thick + 1.2))
        for k in range(8):
            ak = k * math.pi / 4.0
            parts.append(make_domed_bead_mm(0.76 * r * math.cos(ak), 0.76 * r * math.sin(ak), 1.15, 1.15, z_base=2.0, z_foot=z_thick - 0.4, z_peak=z_thick + 0.55, n_ang=14, n_rad=5))

    m = clip_flat_back(union_all(parts), z_min=0.0)
    if mount == "stitch":
        m = apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=2.6, bar_thick=1.15, tunnel_w=2.0, tunnel_h=1.25, pocket_len=1.8, axis="x")
    elif mount == "magnet":
        m = apply_magnet_pocket(m, cx=0.0, cy=0.0, dia=6.2, depth=1.9)
    return m


def _make_buckle_frame(
    w_mm: float = 56.0,
    h_mm: float = 38.0,
    z_thick: float = 6.2,
    webbing_w: float = 26.0,
    style: str = "oct_armor",
) -> mf.Manifold:
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if style == "hex_winged":
        outer = _subdiv_poly(_sym_poly_from_right([
            (0.0, hh), (0.62 * hw, hh), (hw, 0.38 * hh), (0.88 * hw, 0.0),
            (hw, -0.38 * hh), (0.62 * hw, -hh), (0.0, -hh),
        ]), max_edge=2.6)
    elif style == "butterfly":
        outer = _subdiv_poly(_sym_poly_from_right([
            (0.0, 0.74 * hh), (0.58 * hw, hh), (hw, 0.52 * hh), (0.84 * hw, 0.0),
            (hw, -0.52 * hh), (0.58 * hw, -hh), (0.0, -0.74 * hh),
        ]), max_edge=2.6)
    else:
        c = 0.24 * min(hw, hh)
        outer = _subdiv_poly(_sym_poly_from_right([
            (0.0, hh), (hw - c, hh), (hw, hh - c), (hw, -hh + c), (hw - c, -hh), (0.0, -hh)
        ]), max_edge=2.6)
    body = _beveled_plaque(outer, z_thick=z_thick, bevel=1.35, name=f"bkl_{style}")
    slot_w = 6.2
    sx = 0.48 * hw
    s_l = _beveled_slot_cutter(slot_w, webbing_w, 0.0, z_thick, flare=0.85, cx=-sx, cy=0.0)
    s_r = _beveled_slot_cutter(slot_w, webbing_w, 0.0, z_thick, flare=0.85, cx=sx, cy=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 8.6, z_base=2.0, z_girdle=z_thick - 0.3, z_apex=z_thick + 1.6)
    rx_r = 0.54 * hw if style in ("hex_winged", "butterfly") else (hw - 4.4)
    ry_r = 0.74 * hh if style in ("hex_winged", "butterfly") else (hh - 4.4)
    rivets = union_all([
        make_domed_bead_mm(sgn_x * rx_r, sgn_y * ry_r, 1.8, 1.8, z_base=2.0, z_foot=z_thick - 0.5, z_peak=z_thick + 0.8, n_ang=16, n_rad=5)
        for sgn_x in (-1.0, 1.0) for sgn_y in (-1.0, 1.0)
    ])
    return clip_flat_back((body - (s_l + s_r)) + gem + rivets, z_min=0.0)


def _make_curved_buckle_frame(
    w_mm: float = 62.0,
    h_mm: float = 42.0,
    r_horiz: float = 44.0,
    z_thick: float = 6.2,
    webbing_w: float = 24.0,
    center_motif: str = "diamond",
) -> mf.Manifold:
    """Curved boot/ankle/waist strap buckle with beveled pass-through slots & sculpted centerpiece."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, hh), (0.72 * hw, hh), (hw, 0.48 * hh), (hw, -0.48 * hh), (0.72 * hw, -hh), (0.0, -hh)
    ]), max_edge=2.4)
    body = _beveled_plaque(outer, z_thick=z_thick, bevel=1.4, name="cbkl_body")
    sx = 0.52 * hw
    s_l = _beveled_slot_cutter(6.2, webbing_w, 0.0, z_thick, flare=0.85, cx=-sx, cy=0.0)
    s_r = _beveled_slot_cutter(6.2, webbing_w, 0.0, z_thick, flare=0.85, cx=sx, cy=0.0)
    if center_motif == "spade":
        ctr = _beveled_plaque(_spade_poly(7.0, 9.2, 0.0), z_thick=z_thick + 2.2, bevel=1.0, name="cbkl_sp")
    elif center_motif == "star":
        ctr = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.8, 12.2, 12.2, 3.4, 3.4, z_base=2.0, z_skirt=z_thick - 0.2, z_valley=z_thick + 0.8, z_apex=z_thick + 2.6)
    else:
        ctr = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 10.6, z_base=2.0, z_girdle=z_thick + 0.2, z_apex=z_thick + 2.4)
    rivs = union_all([
        make_domed_bead_mm(sgn_x * (hw - 4.8), sgn_y * (hh - 4.8), 1.9, 1.9, z_base=2.0, z_foot=z_thick - 0.4, z_peak=z_thick + 0.9, n_ang=16, n_rad=5)
        for sgn_x in (-1.0, 1.0) for sgn_y in (-1.0, 1.0)
    ])
    flat = clip_flat_back_mm((body - (s_l + s_r)) + ctr + rivs)
    return apply_mw99_dome_wrap(flat, r_horiz=r_horiz, r_vert=None, bridges=None, max_edge_mm=2.0)


def _make_curved_cuff_clasp(
    w_mm: float = 68.0,
    h_mm: float = 36.0,
    r_horiz: float = 38.0,
    z_thick: float = 6.2,
    style: str = "fluted",
) -> mf.Manifold:
    """Curved wrist/sleeve/forearm filigree cuff clasp with hidden underside elastic bridges."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, hh), (0.58 * hw, 0.88 * hh), (hw, 0.42 * hh), (hw, -0.42 * hh), (0.58 * hw, -0.88 * hh), (0.0, -hh)
    ]), max_edge=2.4)
    base = _beveled_plaque(outer, z_thick=z_thick, bevel=1.5, recess_inset=4.6, z_recess=z_thick - 1.8, name=f"cuff_{style}")
    parts = [base]
    if style == "thorn":
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 0.48 * hw, 0.78 * hh, 0.78 * hh, 4.6, 4.6, z_base=2.0, z_skirt=z_thick - 0.6, z_valley=z_thick + 0.4, z_apex=z_thick + 2.4))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.6, z_base=3.0, z_girdle=z_thick + 0.6, z_apex=z_thick + 2.8))
    elif style == "web":
        for deg in (-32.0, 32.0):
            r = math.radians(deg)
            parts.append(_beveled_bar_2d((-0.78 * hw * math.cos(r), -0.78 * hh * math.sin(r)), (0.78 * hw * math.cos(r), 0.78 * hh * math.sin(r)), width=3.4, z_thick=z_thick + 0.6, bevel=0.55))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 9.2, z_base=2.6, z_girdle=z_thick + 0.4, z_apex=z_thick + 2.6))
    elif style == "solar":
        parts.append(make_radial_star_mm(0.0, 0.0, 8, 0.74 * hh, 0.56 * hh, 0.30 * hh, z_base=2.0, z_skirt=z_thick - 0.4, z_valley=z_thick + 0.6, z_apex=z_thick + 2.6))
    else:  # fluted / astrolabe
        r_in, r_out = _circle_ring(0.42 * hh, 0.64 * hh, n=56)
        parts.append(build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(z_thick - 1.4, z_thick + 1.4, 0.50, 0.65, 0.50), n_u=18, z_base=1.8))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 8.0, z_base=2.6, z_girdle=z_thick + 0.2, z_apex=z_thick + 2.6))
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(0.76 * hw, 0.0, 2.6, 2.6, z_base=2.0, z_foot=z_thick - 0.2, z_peak=z_thick + 1.4, n_ang=18, n_rad=6),
    ]))
    parts.append(rivs)
    flat = clip_flat_back_mm(union_all(parts))
    br_l = _make_clean_underside_bridge(-0.48 * hw, 0.0, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(0.48 * hw, 0.0, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br_l + br_r, r_horiz=r_horiz, r_vert=None, bridges=None, max_edge_mm=2.0)


def _make_hem_or_sash_medallion(
    dia_mm: float = 58.0,
    z_thick: float = 6.4,
    style: str = "star8",
    mount: str = "brooch_magnet",
) -> mf.Manifold:
    """Substantial beveled coat-hem / sash / cloak medallion with crisp paint V-grooves & hidden rear mount."""
    r = 0.5 * dia_mm
    parts: list[mf.Manifold] = []
    if style == "hex_shield":
        a6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
        outer = _subdiv_poly(np.column_stack([0.88 * r * np.cos(a6), 1.08 * r * np.sin(a6)]), max_edge=2.6)
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.8, recess_inset=4.8, z_recess=z_thick - 1.8, name="med_hex"))
        parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 0.44 * r, 0.62 * r, 0.34 * r, 0.48 * r, 0.22 * r, 0.32 * r, z_base=2.0, z_skirt=z_thick - 1.0, z_ridge=z_thick + 1.4, z_groove=z_thick - 0.6))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.21 * r, 0.30 * r, z_base=3.0, z_girdle=z_thick + 0.4, z_apex=z_thick + 2.6))
    elif style == "oct_slash":
        a8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
        outer = _subdiv_poly(np.column_stack([r * np.cos(a8), r * np.sin(a8)]), max_edge=2.6)
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.8, recess_inset=5.0, z_recess=z_thick - 1.8, name="med_oct"))
        parts.append(_beveled_bar_2d((-0.56 * r, -0.56 * r), (0.56 * r, 0.56 * r), width=5.0, z_thick=z_thick + 1.0, bevel=0.8))
        parts.append(_beveled_bar_2d((-0.56 * r, 0.56 * r), (0.56 * r, -0.56 * r), width=4.2, z_thick=z_thick + 0.6, bevel=0.7))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.28 * r, 0.40 * r, z_base=3.0, z_girdle=z_thick + 0.8, z_apex=z_thick + 2.8))
    elif style == "clover_casino":
        a = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
        rad = r * (0.72 + 0.28 * np.power(np.abs(np.cos(2.0 * a)), 0.7))
        outer = _ccw(np.column_stack([rad * np.cos(a), rad * np.sin(a)]))
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.6, recess_inset=4.4, z_recess=z_thick - 1.8, name="med_clov"))
        parts.append(_beveled_plaque(_spade_poly(0.38 * r, 0.48 * r, 0.0), z_thick=z_thick + 1.6, bevel=0.9, name="med_sp"))
    elif style == "musical_star_pearl":
        # Robin's celestial singer scalloped pearl-ring medallion (12 perimeter pearls + fluted staff ring + 8-pt star!)
        a = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
        rad = r * (0.93 + 0.07 * np.cos(12.0 * a))
        outer = _ccw(np.column_stack([rad * np.cos(a), rad * np.sin(a)]))
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.8, recess_inset=5.2, z_recess=z_thick - 2.0, name="med_rob"))
        r_in, r_out = _circle_ring(0.56 * r, 0.70 * r, n=64)
        parts.append(build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(z_thick - 1.6, z_thick + 1.4, z_thick + 1.6, z_thick - 0.2), n_u=20, z_base=1.8))
        parts.append(make_radial_star_mm(0.0, 0.0, 8, 0.62 * r, 0.44 * r, 0.22 * r, z_base=2.0, z_skirt=z_thick - 0.6, z_valley=z_thick + 0.5, z_apex=z_thick + 2.8))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.16 * r, 0.24 * r, z_base=3.0, z_girdle=z_thick + 1.0, z_apex=z_thick + 3.2))
        for k in range(12):
            ak = k * math.pi / 6.0
            parts.append(make_domed_bead_mm(0.84 * r * math.cos(ak), 0.84 * r * math.sin(ak), 2.3, 2.3, z_base=2.0, z_foot=z_thick - 0.2, z_peak=z_thick + 1.6, n_ang=16, n_rad=5))
    elif style == "amphoreus_laurel_sun":
        # Aglaea's Amphoreus Goldweaver sunburst + sculpted Greek laurel wreath hip brooch!
        a = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        outer = _ccw(np.column_stack([r * np.cos(a), 0.92 * r * np.sin(a)]))
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.8, recess_inset=5.2, z_recess=z_thick - 1.8, name="med_agl"))
        parts.append(make_radial_star_mm(0.0, 0.0, 12, 0.78 * r, 0.58 * r, 0.30 * r, z_base=2.0, z_skirt=z_thick - 0.8, z_valley=z_thick + 0.4, z_apex=z_thick + 2.8))
        leaf = build_laurel_leaf_blade(length_mm=0.46 * r, width_mm=0.20 * r, z_peak=z_thick + 2.0)
        wreath_r = union_all([
            leaf.rotate([0.0, 0.0, -35.0]).translate([0.52 * r, -0.34 * r, 0.0]),
            leaf.rotate([0.0, 0.0, -10.0]).translate([0.62 * r, 0.02 * r, 0.0]),
            leaf.rotate([0.0, 0.0, 22.0]).translate([0.48 * r, 0.36 * r, 0.0]),
        ])
        parts.append(mirror_x_union(wreath_r))
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.22 * r, 0.22 * r, z_base=2.6, z_foot=z_thick + 0.8, z_peak=z_thick + 3.0, n_ang=22, n_rad=7))
    elif style == "xianzhou_cloud":
        # Feixiao's Xianzhou Yaoqing carved ruyi-cloud & wind-fin medallion!
        a = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        rad = r * (0.86 + 0.14 * np.power(np.abs(np.cos(2.0 * a)), 0.65))
        outer = _ccw(np.column_stack([rad * np.cos(a), rad * np.sin(a)]))
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.8, recess_inset=4.8, z_recess=z_thick - 1.8, name="med_fx"))
        r_in, r_out = _circle_ring(0.50 * r, 0.68 * r, n=56)
        parts.append(build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(z_thick - 1.2, z_thick + 1.6, 0.50, 0.65, 0.52), n_u=18, z_base=1.8))
        parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 0.42 * r, 0.54 * r, 0.32 * r, 0.42 * r, 0.20 * r, 0.26 * r, z_base=2.0, z_skirt=z_thick - 0.6, z_ridge=z_thick + 1.8, z_groove=z_thick - 0.2))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.19 * r, 0.25 * r, z_base=3.0, z_girdle=z_thick + 0.8, z_apex=z_thick + 2.8))
        for deg in (0.0, 90.0, 180.0, 270.0):
            rad_k = math.radians(deg)
            parts.append(make_domed_bead_mm(0.68 * r * math.cos(rad_k), 0.68 * r * math.sin(rad_k), 3.0, 3.0, z_base=2.0, z_foot=z_thick, z_peak=z_thick + 2.0, n_ang=18, n_rad=6))
    elif style == "astrolabe_compass":
        # Anaxa's alchemical astrolabe compass-rose coat-hem medallion (12-gon bezel + crossed ecliptics + 4 cardinal pointers!)
        a12 = np.linspace(0.0, 2.0 * math.pi, 12, endpoint=False) + math.pi / 12.0
        outer = _subdiv_poly(np.column_stack([r * np.cos(a12), r * np.sin(a12)]), max_edge=2.4)
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.6, recess_inset=4.6, z_recess=z_thick - 1.8, name="med_anx"))
        r_in, r_out = _circle_ring(0.56 * r, 0.72 * r, n=64)
        parts.append(build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(z_thick - 1.4, z_thick + 1.4, z_thick + 1.6, z_thick - 0.2), n_u=18, z_base=1.8))
        parts.append(_beveled_bar_2d((-0.72 * r, -0.34 * r), (0.72 * r, 0.34 * r), width=3.4, z_thick=z_thick + 0.8, bevel=0.6))
        parts.append(_beveled_bar_2d((-0.72 * r, 0.34 * r), (0.72 * r, -0.34 * r), width=3.4, z_thick=z_thick + 0.8, bevel=0.6))
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, 0.78 * r, 0.78 * r, 0.78 * r, 3.6, 3.6, z_base=2.0, z_skirt=z_thick - 0.6, z_valley=z_thick + 0.4, z_apex=z_thick + 2.6))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.20 * r, 0.28 * r, z_base=3.0, z_girdle=z_thick + 0.8, z_apex=z_thick + 2.8))
    else:  # star8 fallback
        a = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
        outer = _ccw(np.column_stack([r * np.cos(a), r * np.sin(a)]))
        parts.append(_beveled_plaque(outer, z_thick=z_thick, bevel=1.8, recess_inset=5.0, z_recess=z_thick - 1.8, name="med_circ"))
        parts.append(make_radial_star_mm(0.0, 0.0, 8, 0.72 * r, 0.54 * r, 0.28 * r, z_base=2.0, z_skirt=z_thick - 0.8, z_valley=z_thick + 0.2, z_apex=z_thick + 2.4))
        for k in range(8):
            ak = k * math.pi / 4.0
            parts.append(make_domed_bead_mm(0.84 * r * math.cos(ak), 0.84 * r * math.sin(ak), 2.1, 2.1, z_base=2.0, z_foot=z_thick - 0.3, z_peak=z_thick + 1.2, n_ang=16, n_rad=5))
    m = clip_flat_back_mm(union_all(parts))
    if mount == "brooch_magnet":
        return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=min(26.0, 0.50 * dia_mm), brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])
    return apply_recessed_stitch_tunnel(apply_magnet_pocket(m, 0.0, 0.0, 8.2, 2.0), cx=0.0, cy=0.22 * dia_mm, bar_width=3.0, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.4, pocket_len=2.0, axis="x")


def _make_curved_boot_chevron(
    w_mm: float = 48.0,
    h_mm: float = 42.0,
    r_horiz: float = 36.0,
    z_thick: float = 5.4,
    double_tier: bool = False,
) -> mf.Manifold:
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    v_poly = _subdiv_poly(_sym_poly_from_right([
        (0.0, -0.08 * hh), (0.52 * hw, 0.50 * hh), (0.88 * hw, hh), (hw, 0.72 * hh),
        (0.56 * hw, 0.04 * hh), (0.24 * hw, -0.58 * hh), (0.0, -hh),
    ]), max_edge=2.2)
    base = _beveled_plaque(v_poly, z_thick=z_thick, bevel=1.4, name="boot_v")
    parts = [base]
    if double_tier:
        u_poly = _subdiv_poly(_sym_poly_from_right([
            (0.0, 0.46 * hh), (0.48 * hw, 0.96 * hh), (0.62 * hw, 0.80 * hh), (0.0, 0.16 * hh),
        ]), max_edge=2.0)
        parts.append(_beveled_plaque(u_poly, z_thick=z_thick + 0.6, bevel=1.1, name="boot_u"))
        parts.append(_beveled_bar_2d((0.0, -0.42 * hh), (0.0, 0.48 * hh), width=5.6, z_thick=z_thick + 0.8, bevel=0.8, z_base=0.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, -0.48 * hh, 4.8, 8.2, z_base=1.8, z_girdle=z_thick + 0.4, z_apex=z_thick + 2.4))
    flat = clip_flat_back_mm(union_all(parts))
    br = _make_clean_underside_bridge(0.0, -0.34 * hh, tun_w=6.8, tun_h=2.2, length=7.4, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br, r_horiz=r_horiz, r_vert=None, bridges=None, max_edge_mm=2.0)


def _make_coat_frog_clasp(w_mm: float = 40.0, h_mm: float = 20.0, style: str = "xianzhou") -> mf.Manifold:
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    if style == "xianzhou":
        bar = _chamfered_box(1.55 * hw, 0.44 * hh, 4.8, bevel=0.8, cx=0.0, cy=0.0, z0=0.0)
        loop_r = make_jump_ring_eyelet(0.76 * hw, 0.0, outer_r=0.52 * hh, hole_r=0.22 * hh, z_base=0.0, z_top=4.8, bevel=0.75, n_seg=32)
        knot = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.2, 8.2, 5.8, 5.8, 3.0, 3.0, z_base=0.0, z_skirt=2.0, z_ridge=5.6, z_groove=3.6)
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 2.8, 2.8, z_base=2.2, z_girdle=4.6, z_apex=6.4)
        m = clip_flat_back(bar + mirror_x_union(loop_r) + knot + gem, z_min=0.0)
    else:
        outer = _sym_poly_from_right([(0.0, hh), (0.76 * hw, hh), (hw, 0.42 * hh), (hw, -0.42 * hh), (0.76 * hw, -hh), (0.0, -hh)])
        m = _beveled_plaque(outer, z_thick=5.2, bevel=1.0, recess_inset=3.4, z_recess=3.6, name="frog_sch")
        m = m + make_faceted_diamond_gem_mm(0.0, 0.0, 7.0, 4.4, z_base=2.0, z_girdle=4.8, z_apex=6.4)
        for sx in (-0.64 * hw, 0.64 * hw):
            m = m + make_domed_bead_mm(sx, 0.0, 2.0, 2.0, z_base=2.0, z_foot=4.8, z_peak=6.0, n_ang=16, n_rad=5)
        m = clip_flat_back(m, z_min=0.0)
    return apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="x")


def _make_themed_collar_tip(style: str = "genius_star") -> mf.Manifold:
    """Character-bespoke beveled collar pinch tip (hidden rear click-in clip slot + sculpted emblem overlay)."""
    base = motif_collar_tip_spear(28.0, 36.0, with_clip_slot=True)
    if style == "genius_star":
        emb = union_all([
            make_orthogonal_4pt_star_mm(0.0, -3.5, 6.2, 8.2, 8.2, 2.2, 2.2, z_base=2.2, z_skirt=4.0, z_valley=4.8, z_apex=6.4),
            make_domed_bead_mm(0.0, 7.5, 2.1, 2.1, z_base=2.2, z_foot=4.2, z_peak=5.6, n_ang=16, n_rad=5),
        ])
    elif style == "casino_spade":
        emb = union_all([
            _beveled_plaque(_spade_poly(5.6, 6.8, cy=-3.5), z_thick=6.2, bevel=0.85, name="ctip_spade").translate([0.0, 0.0, 0.0]),
            make_faceted_diamond_gem_mm(0.0, 7.2, 2.4, 3.2, z_base=2.2, z_girdle=4.6, z_apex=6.0),
        ])
    else:  # spider_hourglass (Kafka)
        emb = union_all([
            make_faceted_diamond_gem_mm(0.0, -0.5, 3.2, 4.4, z_base=2.2, z_girdle=4.6, z_apex=6.2),
            make_faceted_diamond_gem_mm(0.0, -7.8, 3.6, 5.2, z_base=2.2, z_girdle=4.6, z_apex=6.4),
            make_domed_bead_mm(0.0, 7.6, 1.8, 1.8, z_base=2.2, z_foot=4.2, z_peak=5.5, n_ang=16, n_rad=5),
        ])
    # Re-ensure rear clip slot stays unobstructed (base already has clip slot below Z=2.2; emb starts at Z>=2.2!)
    return clip_flat_back(base + (emb - _chamfered_box(40.0, 50.0, 2.4, bevel=0.0, cx=0.0, cy=0.0, z0=-0.2)), z_min=0.0)


# ===========================================================================
# C001 — CASTORICE (Amphoreus)
# ===========================================================================
def c001_h01_butterfly_deathflower_brooch() -> mf.Manifold:
    """Castorice's Bespoke Butterfly Death-Flower Filigree Chest Brooch (`84 x 66 mm`, flat Z=0)."""
    a = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)

    fw_rx, fw_ry = 19.5, 12.2
    fw_x = fw_rx * ca * (1.0 + 0.14 * sa)
    fw_y = fw_ry * sa * (1.0 - 0.10 * ca)
    fw_out = _rot_pts(np.column_stack([fw_x, fw_y]), 22.0) + np.array([-23.5, 11.5])
    fw_in = _rot_pts(np.column_stack([0.66 * fw_x, 0.60 * fw_y]), 22.0) + np.array([-23.5, 11.5])
    fw_loop = build_closed_ring_ribbon_mm(fw_in, fw_out, prof_concave_fluted_band(2.0, 7.8, 8.2, 5.2), n_u=24, z_base=-1.6, name="cas_fw")

    hw_rx, hw_ry = 15.2, 9.8
    hw_x = hw_rx * ca * (1.0 - 0.16 * np.abs(sa))
    hw_y = hw_ry * sa
    hw_out = _rot_pts(np.column_stack([hw_x, hw_y]), -42.0) + np.array([-14.5, -15.5])
    hw_in = _rot_pts(np.column_stack([0.62 * hw_x, 0.56 * hw_y]), -42.0) + np.array([-14.5, -15.5])
    hw_loop = build_closed_ring_ribbon_mm(hw_in, hw_out, prof_concave_fluted_band(2.0, 7.6, 8.0, 5.0), n_u=22, z_base=-1.65, name="cas_hw")

    # Inner wing veins cleanly welded into the closed wing loops (zero poke-out, zero kissing edge!)
    uv_in = np.array([[-6.0, 4.8], [-20.0, 10.2], [-34.5, 14.8]])
    uv_out = np.array([[-6.0, 8.8], [-21.0, 14.8], [-36.0, 18.5]])
    lv_in, lv_out = _ribbon_lr_perp([(-5.2, -9.2), (-15.2, -15.6), (-23.9, -24.7)], [2.1, 2.3, 1.8], n_out=18)
    ant_in = np.array([[-2.4, 13.5], [-6.4, 22.5], [-11.8, 29.8]])
    ant_out = np.array([[-4.8, 13.5], [-8.8, 23.2], [-14.2, 31.2]])

    half_L = union_all([
        fw_loop,
        hw_loop,
        build_sculpted_ribbon_mm(uv_in, uv_out, prof_baroque_keel(2.3, 7.3, 0.50, 0.65, 0.45), n_s=48, n_u=18, z_base=-1.52, name="cas_uv"),
        build_sculpted_ribbon_mm(lv_in, lv_out, prof_baroque_keel(2.3, 7.1, 0.50, 0.65, 0.45), n_s=44, n_u=18, z_base=-1.54, name="cas_lv"),
        build_sculpted_ribbon_mm(ant_in, ant_out, prof_baroque_keel(1.9, 6.2, 0.50, 0.65, 0.50), n_s=40, n_u=16, z_base=-1.50, min_tip_w_mm=1.2, name="cas_ant"),
        make_faceted_diamond_gem_mm(-23.0, 12.2, 4.6, 6.6, z_base=-1.2, z_girdle=5.2, z_apex=8.8, rot_deg=-64.0, name="cas_wgem"),
        make_domed_bead_mm(-14.8, -15.6, 3.6, 3.6, z_base=-1.2, z_foot=3.6, z_peak=8.0, n_ang=22, n_rad=8, name="cas_lbead"),
        make_domed_bead_mm(-13.0, 30.8, 2.3, 2.3, z_base=-1.2, z_foot=2.8, z_peak=6.4, n_ang=18, n_rad=6, name="cas_abead"),
    ])

    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.8, 20.5, 9.8, 16.0, 6.4, 11.0, z_base=-1.6, z_skirt=3.4, z_ridge=9.8, z_groove=4.8, name="cas_bez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 10.2, z_base=3.4, z_girdle=6.8, z_apex=11.4, name="cas_gem")
    crown_star = make_orthogonal_4pt_star_mm(0.0, 18.5, 6.8, 9.8, 6.5, 2.6, 2.6, z_base=-1.4, z_skirt=2.4, z_valley=5.0, z_apex=8.6, name="cas_cst")
    tail_drop = make_faceted_diamond_gem_mm(0.0, -23.0, 4.4, 9.0, z_base=-1.4, z_girdle=4.4, z_apex=8.0, name="cas_td")

    m = clip_flat_back_mm(union_all([mirror_x_union(half_L), bez, gem, crown_star, tail_drop]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])


def c001_h02_curved_amphoreus_corset_plaque() -> mf.Manifold:
    """Castorice's Curved Amphoreus Corset Scroll Filigree Plaque (`114 x 54 mm` arc, hidden underside bridges!)."""
    bL_in = np.array([[-56.0, -11.5], [-36.0, -15.5], [-16.0, -12.0], [0.0, -14.5]])
    bL_out = np.array([[-56.0, -2.5], [-36.0, -6.0], [-16.0, -2.5], [0.0, -5.5]])
    sL_in = np.array([[-6.0, 6.0], [-22.0, 11.0], [-40.0, 7.0], [-52.0, -2.0]])
    sL_out = np.array([[-6.0, 14.0], [-24.0, 21.0], [-44.0, 16.0], [-56.0, 3.0]])
    tL_in = np.array([[-10.0, -10.5], [-24.0, -19.5], [-38.0, -16.5]])
    tL_out = np.array([[-10.0, -17.0], [-26.0, -27.0], [-43.0, -21.5]])

    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 7.4, 7.8, 4.8), n_s=130, n_u=26, z_base=-1.6, name="cas_cb")
    sL = build_sculpted_ribbon_mm(sL_in, sL_out, prof_baroque_keel(2.0, 8.2, 0.50, 0.65, 0.45), n_s=72, n_u=24, z_base=-1.6, name="cas_csL")
    sR = build_sculpted_ribbon_mm(mirror_x(sL_in), mirror_x(sL_out), prof_baroque_keel(2.0, 8.2, 0.50, 0.65, 0.45), n_s=72, n_u=24, z_base=-1.63, name="cas_csR")
    tL = build_sculpted_ribbon_mm(tL_in, tL_out, prof_acanthus_blade(1.8, 1.8, 7.2, 0.46), n_s=56, n_u=20, z_base=-1.55, name="cas_ctL")
    tR = build_sculpted_ribbon_mm(mirror_x(tL_in), mirror_x(tL_out), prof_acanthus_blade(1.8, 1.8, 7.2, 0.46), n_s=56, n_u=20, z_base=-1.58, name="cas_ctR")

    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 14.5, 22.0, 11.2, 17.5, 7.6, 12.2, z_base=-1.6, z_skirt=3.0, z_ridge=9.6, z_groove=4.6, name="cas_cbez")
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 7.0, 11.4, z_base=3.2, z_girdle=6.6, z_apex=11.2, name="cas_cgem")
    struts_r = union_all([
        _beveled_bar_2d((22.0, -9.0), (22.0, 14.0), width=4.6, z_thick=6.0, bevel=0.8),
        make_domed_bead_mm(22.0, 3.0, 3.6, 3.6, z_base=0.0, z_foot=3.6, z_peak=8.2, n_ang=22, n_rad=8),
        make_domed_bead_mm(42.0, 4.0, 3.2, 3.2, z_base=0.0, z_foot=3.2, z_peak=7.4, n_ang=20, n_rad=7),
    ])
    flat = clip_flat_back_mm(union_all([band, sL, sR, tL, tR, bez, gem, mirror_x_union(struts_r)]))
    # Compact clean underside bridges strictly tucked behind the solid band & bezel (ZERO front visibility!)
    brs = [
        _make_clean_underside_bridge(-36.0, -10.8, tun_w=8.4, tun_h=2.4, length=6.8, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(0.0, 0.0, tun_w=10.4, tun_h=2.6, length=9.0, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(36.0, -10.8, tun_w=8.4, tun_h=2.4, length=6.8, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=104.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def c001_h03_curved_butterfly_hairpin() -> mf.Manifold:
    """Castorice's Curved Butterfly-Wing Hairpin Ornament (`58 x 44 mm` arc, 100% hidden rear bridge!)."""
    w1_in, w1_out = _ribbon_lr_perp(
        [(-20.0, -3.0), (-5.0, 10.0), (15.0, 17.5), (29.2, 11.8), (20.0, -4.0), (-7.0, -7.2)],
        [2.4, 3.6, 4.2, 3.2, 2.8, 2.2],
        n_out=28,
    )
    w2_in, w2_out = _ribbon_lr_perp(
        [(-16.0, -9.5), (1.0, -12.8), (14.2, -20.2), (4.0, -24.2)],
        [2.6, 2.8, 2.4, 2.0],
        n_out=20,
    )
    # Sculpted tapered wing-vein panel so the rear clip bridge hides completely behind solid front filigree!
    rib_in = np.array([[-15.0, -6.5], [0.0, -2.5], [16.0, 3.0]])
    rib_out = np.array([[-15.0, 0.5], [0.0, 5.5], [18.0, 10.0]])
    rib = build_sculpted_ribbon_mm(rib_in, rib_out, prof_baroque_keel(2.0, 6.8, 0.50, 0.65, 0.45), n_s=48, n_u=18, z_base=-1.5, name="cas_hrib")
    parts = [
        build_sculpted_ribbon_mm(w1_in, w1_out, prof_concave_fluted_band(2.0, 7.4, 7.8, 4.8), n_s=84, n_u=24, z_base=-1.52, name="cas_hw1"),
        build_sculpted_ribbon_mm(w2_in, w2_out, prof_acanthus_blade(1.8, 1.8, 7.0, 0.46), n_s=64, n_u=22, z_base=-1.55, name="cas_hw2"),
        rib,
        make_beveled_diamond_bezel_mm(-13.0, -3.5, 9.6, 12.0, 7.0, 9.0, 4.2, 5.6, z_base=-1.4, z_skirt=2.8, z_ridge=8.4, z_groove=4.2, rot_deg=-18.0, name="cas_hbez"),
        make_faceted_diamond_gem_mm(-13.0, -3.5, 4.0, 5.4, z_base=2.8, z_girdle=5.8, z_apex=9.4, rot_deg=-18.0, name="cas_hgem"),
        make_domed_bead_mm(9.0, 4.5, 3.0, 3.0, z_base=-1.0, z_foot=3.2, z_peak=7.4, n_ang=20, n_rad=7, name="cas_hb1"),
        make_domed_bead_mm(6.0, -16.0, 2.6, 2.6, z_base=-1.0, z_foot=2.8, z_peak=6.6, n_ang=18, n_rad=6, name="cas_hb2"),
    ]
    flat = clip_flat_back_mm(union_all(parts))
    # Single compact clean underside hair-clip bridge hidden 100% behind the solid wing-root bezel & rib!
    br = _make_clean_underside_bridge(-8.0, -2.5, tun_w=9.2, tun_h=2.4, length=7.2, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br, r_horiz=82.0, r_vert=135.0, bridges=None, max_edge_mm=2.0)


def c001_h04_curved_back_deathblossom_bustle() -> mf.Manifold:
    """Castorice's Curved Back-Waist Death-Blossom Bustle Clasp (`96 x 64 mm` arc, matching C001 tile 2!)."""
    # 6-petal faceted death-flower centerpiece + twin sweeping Amphoreus bustle ribbon tails
    a = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    rad = 26.0 * (0.58 + 0.42 * np.power(np.abs(np.cos(3.0 * a)), 0.65))
    fl_poly = _ccw(np.column_stack([rad * np.cos(a), rad * np.sin(a)]))
    flower = _beveled_plaque(fl_poly, z_thick=7.6, bevel=2.2, name="cas_bfl")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.5, 16.5, 9.6, 12.8, 6.2, 8.4, z_base=1.8, z_skirt=4.8, z_ridge=10.2, z_groove=5.8, name="cas_bbez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 8.0, z_base=4.0, z_girdle=7.8, z_apex=12.0, name="cas_bgem")
    # Sweeping twin bow-wing ribbon arches fanning out to ±48 mm
    rb_in = np.array([[16.0, -6.0], [32.0, -3.0], [46.0, 8.0]])
    rb_out = np.array([[16.0, 6.0], [34.0, 10.0], [48.0, 18.0]])
    tl_in = np.array([[14.0, -14.0], [28.0, -24.0], [40.0, -28.0]])
    tl_out = np.array([[14.0, -6.0], [30.0, -14.0], [44.0, -21.0]])
    wing_r = union_all([
        build_sculpted_ribbon_mm(rb_in, rb_out, prof_concave_fluted_band(2.0, 7.6, 8.0, 5.0), n_s=54, n_u=22, z_base=-1.4, name="cas_br1"),
        build_sculpted_ribbon_mm(tl_in, tl_out, prof_acanthus_blade(1.8, 1.8, 7.4, 0.46), n_s=48, n_u=20, z_base=-1.45, name="cas_br2"),
        make_domed_bead_mm(32.0, 3.0, 3.2, 3.2, z_base=0.0, z_foot=3.8, z_peak=8.2, n_ang=20, n_rad=7),
    ])
    flat = clip_flat_back_mm(union_all([flower, bez, gem, mirror_x_union(wing_r)]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=104.0, r_vert=None,
        bridges=[(-26.0, 0.0, 10.4, 2.6, 8.8, "y"), (26.0, 0.0, 10.4, 2.6, 8.8, "y")],
        max_edge_mm=2.0,
    )


# ===========================================================================
# C002 — THE HERTA (Genius Society — Witch SP)
# ===========================================================================
def c002_h01_curved_keyhole_witch_hat_crest() -> mf.Manifold:
    """The Herta's Curved Baroque Keyhole Witch-Hat Crest (`124 x 62 mm` arc, hat-curved!)."""
    s1_in = np.array([[-12.0, -6.0], [-28.0, -4.0], [-46.0, 5.0], [-60.0, 16.0]])
    s1_out = np.array([[-12.0, 4.0], [-30.0, 8.0], [-50.0, 17.0], [-63.0, 25.0]])
    s2_in = np.array([[-14.0, -12.0], [-30.0, -15.0], [-46.0, -9.0]])
    s2_out = np.array([[-14.0, -4.5], [-32.0, -7.0], [-50.0, -1.0]])
    esc_o = _subdiv_poly(np.column_stack([
        19.5 * np.cos(np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)),
        27.0 * np.sin(np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)),
    ]), max_edge=2.6)
    esc = _beveled_plaque(esc_o, z_thick=8.2, bevel=2.4, recess_inset=4.6, z_recess=5.2, name="herta_esc")
    kh_circ = mf.Manifold.cylinder(4.2, 5.2, 5.6, circular_segments=32).translate([0.0, 7.2, 3.0])
    kh_slot = _beveled_polygon_prism(np.array([[-3.2, 5.0], [3.2, 5.0], [5.4, -14.0], [-5.4, -14.0]]), z_thick=4.2, bevel=0.6, z_base=3.0, name="herta_kh")
    esc_keyed = esc - (kh_circ + kh_slot)
    crown = make_orthogonal_4pt_star_mm(0.0, 28.0, 10.5, 14.5, 9.5, 3.6, 3.6, z_base=-1.0, z_skirt=2.4, z_valley=5.4, z_apex=9.8, name="herta_hc")
    gem = make_faceted_diamond_gem_mm(0.0, 28.0, 3.8, 5.6, z_base=3.0, z_girdle=7.0, z_apex=10.8, name="herta_hcg")
    w_r = union_all([
        build_sculpted_ribbon_mm(mirror_x(s1_in), mirror_x(s1_out), prof_concave_fluted_band(2.0, 7.6, 8.2, 5.0), n_s=76, n_u=24, z_base=-1.6, name="herta_w1"),
        build_sculpted_ribbon_mm(mirror_x(s2_in), mirror_x(s2_out), prof_baroque_keel(2.0, 7.4, 0.50, 0.65, 0.48), n_s=56, n_u=20, z_base=-1.6, name="herta_w2"),
        make_domed_bead_mm(34.0, 10.0, 3.4, 3.4, z_base=0.0, z_foot=3.6, z_peak=8.2, n_ang=22, n_rad=8),
        make_domed_bead_mm(50.0, 14.0, 2.8, 2.8, z_base=0.0, z_foot=3.2, z_peak=7.4, n_ang=20, n_rad=7),
    ])
    flat = clip_flat_back_mm(union_all([esc_keyed, crown, gem, mirror_x_union(w_r)]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=84.0, r_vert=None,
        bridges=[(-36.0, 2.0, 10.4, 2.6, 9.6, "y"), (0.0, -4.0, 10.4, 2.6, 11.2, "y"), (36.0, 2.0, 10.4, 2.6, 9.6, "y")],
        max_edge_mm=2.0,
    )


def c002_h02_ornate_keyhead_chest_brooch() -> mf.Manifold:
    """The Herta's Oversized Ornate Key-Head Corset Chest Brooch (`60 x 86 mm`, flat Z=0)."""
    t = np.linspace(0.0, math.pi, 18)
    hx = 18.0 * np.power(np.sin(t), 3)
    hy = 14.0 * np.cos(t) - 5.0 * np.cos(2 * t) - 2.0 * np.cos(3 * t) - np.cos(4 * t)
    bL_out = np.column_stack([-hx * 1.65, hy * 1.45 + 14.0])
    bL_in = np.column_stack([-hx * 1.15, hy * 0.96 + 14.0])
    bL_out[0, 0] = 0.0; bL_out[-1, 0] = 0.0
    bL_in[0, 0] = 0.0; bL_in[-1, 0] = 0.0
    bow = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 8.2, 8.6, 5.4), n_s=130, n_u=28, z_base=-1.6, name="herta_kbow")
    esc_pts = _sym_poly_from_right([
        (0.0, 28.0), (14.5, 22.0), (18.0, 8.0), (12.5, -14.0), (16.0, -24.0), (8.5, -36.0), (0.0, -42.0)
    ])
    esc = _beveled_plaque(esc_pts, z_thick=8.0, bevel=2.2, name="herta_kesc")
    kh_c = mf.Manifold.cylinder(4.5, 5.8, 6.2, circular_segments=32).translate([0.0, 12.0, 4.4])
    kh_s = _beveled_polygon_prism(np.array([[-3.4, 9.0], [3.4, 9.0], [5.8, -12.0], [-5.8, -12.0]]), z_thick=4.5, bevel=0.6, z_base=4.4, name="herta_khs")
    r_in, r_out = _circle_ring(5.8, 9.2, n=48, cx=0.0, cy=12.0)
    k_ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(4.2, 9.8, 0.50, 0.65, 0.45), n_u=20, z_base=2.0, name="herta_kring")
    vL_in = np.array([[-6.0, -18.0], [-18.0, -15.0], [-25.0, -24.0]])
    vL_out = np.array([[-6.0, -25.0], [-21.0, -23.0], [-29.0, -30.0]])
    vL = build_sculpted_ribbon_mm(vL_in, vL_out, prof_baroque_keel(2.0, 7.6, 0.50, 0.65, 0.45), n_s=48, n_u=20, z_base=-1.5, name="herta_kvL")
    vR = build_sculpted_ribbon_mm(mirror_x(vL_in), mirror_x(vL_out), prof_baroque_keel(2.0, 7.6, 0.50, 0.65, 0.45), n_s=48, n_u=20, z_base=-1.53, name="herta_kvR")
    bot_gem = make_faceted_diamond_gem_mm(0.0, -28.0, 5.2, 8.6, z_base=2.4, z_girdle=6.8, z_apex=10.6, name="herta_kgem")
    top_star = make_orthogonal_4pt_star_mm(0.0, 32.0, 8.5, 11.5, 8.5, 3.2, 3.2, z_base=-1.0, z_skirt=2.4, z_valley=5.4, z_apex=9.4, name="herta_kstar")
    b_mid = 0.5 * (bL_in + bL_out)
    beads = mirror_x_union(union_all([
        make_domed_bead_mm(-float(b_mid[5, 0]), float(b_mid[5, 1]), 3.0, 3.0, z_base=1.0, z_foot=5.2, z_peak=9.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(-float(b_mid[9, 0]), float(b_mid[9, 1]), 2.8, 2.8, z_base=1.0, z_foot=5.2, z_peak=9.0, n_ang=20, n_rad=7),
    ]))
    body = ((esc + bow + vL + vR + top_star) - (kh_c + kh_s)) + k_ring + bot_gem + beads
    m = clip_flat_back_mm(body)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -2.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, -2.0, 8.2)])


def c002_h03_mirror_frame_diamond_pendant() -> mf.Manifold:
    """The Herta's Faceted Mirror-Frame Diamond Pendant (`61 x 88 mm`, flat Z=0 + chain bail)."""
    a = np.linspace(0.0, 2.0 * math.pi, 88, endpoint=False)
    rx_o, ry_o = 23.0, 32.5
    sx = np.cos(a) * (1.0 - 0.14 * np.abs(np.sin(a)))
    sy = np.sin(a) * (1.0 + 0.10 * np.abs(np.sin(a)))
    p_out = np.column_stack([rx_o * sx, ry_o * sy])
    p_in = np.column_stack([0.68 * rx_o * sx, 0.68 * ry_o * sy])
    frame = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 8.0, 8.4, 5.2), n_u=28, z_base=-1.6, name="herta_mfr")
    plate = _beveled_plaque(_ccw(np.column_stack([0.74 * rx_o * sx, 0.74 * ry_o * sy])), z_thick=4.6, bevel=0.8, name="herta_mpl")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.6, 19.6, 10.0, 15.6, 7.2, 11.4, z_base=1.8, z_skirt=4.0, z_ridge=8.6, z_groove=4.8, name="herta_mbez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.6, 10.6, z_base=3.4, z_girdle=6.6, z_apex=10.4, name="herta_mgem")
    prongs = [
        make_orthogonal_4pt_star_mm(0.0, 31.0, 7.5, 9.0, 7.5, 2.6, 2.6, z_base=-0.8, z_skirt=2.2, z_valley=4.8, z_apex=8.4),
        make_orthogonal_4pt_star_mm(0.0, -32.0, 7.5, 7.5, 11.5, 2.6, 2.6, z_base=-0.8, z_skirt=2.2, z_valley=4.8, z_apex=8.4),
        make_orthogonal_4pt_star_mm(22.5, 0.0, 8.0, 6.2, 6.2, 2.4, 2.4, z_base=-0.8, z_skirt=2.2, z_valley=4.8, z_apex=8.4),
        make_orthogonal_4pt_star_mm(-22.5, 0.0, 8.0, 6.2, 6.2, 2.4, 2.4, z_base=-0.8, z_skirt=2.2, z_valley=4.8, z_apex=8.4),
    ]
    beads = [
        make_domed_bead_mm(0.84 * rx_o * math.cos(ak) * (1.0 - 0.14 * abs(math.sin(ak))),
                           0.84 * ry_o * math.sin(ak) * (1.0 + 0.10 * abs(math.sin(ak))),
                           2.2, 2.2, z_base=1.0, z_foot=5.0, z_peak=8.6, n_ang=18, n_rad=6)
        for ak in [math.radians(d) for d in (32, 58, 122, 148, 212, 238, 302, 328)]
    ]
    bail = make_jump_ring_eyelet(0.0, 39.5, outer_r=5.2, hole_r=2.4, z_base=-0.4, z_top=4.8, bevel=0.8, n_seg=36)
    gus = _chamfered_box(6.0, 7.0, 4.8, bevel=0.7, cx=0.0, cy=35.0, z0=0.0)
    m = clip_flat_back_mm(union_all([frame, plate, bez, gem, bail, gus] + prongs + beads))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)])


def c002_h04_curved_baroque_cape_bow_clasp() -> mf.Manifold:
    """The Herta's Curved Baroque Rosette Ribbon-Bow Clasp (`96 x 58 mm` arc, hat/back-cape contoured!)."""
    # Octagonal Genius Society rosette medallion flanked by lush double-looped baroque bow wings!
    a8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    oct_o = _subdiv_poly(np.column_stack([22.0 * np.cos(a8), 22.0 * np.sin(a8)]), max_edge=2.4)
    core = _beveled_plaque(oct_o, z_thick=8.0, bevel=2.0, recess_inset=4.6, z_recess=5.4, name="herta_boct")
    star = make_radial_star_mm(0.0, 0.0, 8, 16.5, 12.0, 6.2, z_base=2.2, z_skirt=5.2, z_valley=7.0, z_apex=10.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 7.6, z_base=4.0, z_girdle=8.0, z_apex=11.6)
    # Closed-loop baroque bow ear on +X (mirrored L/R) + lower forked cape ribbon tails!
    a = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    bx = 16.0 * np.cos(a) * (1.0 + 0.14 * np.cos(a))
    by = 12.0 * np.sin(a)
    bow_out = np.column_stack([31.0 + bx, 4.0 + by])
    bow_in = np.column_stack([31.0 + 0.56 * bx, 4.0 + 0.52 * by])
    bow_r = build_closed_ring_ribbon_mm(bow_in, bow_out, prof_concave_fluted_band(2.0, 7.6, 8.0, 5.0), n_u=22, z_base=-1.4, name="herta_bwr")
    tail_in = np.array([[12.0, -10.0], [26.0, -22.0], [38.0, -27.0]])
    tail_out = np.array([[18.0, -5.0], [33.0, -16.0], [45.0, -22.0]])
    tail_r = build_sculpted_ribbon_mm(tail_in, tail_out, prof_baroque_keel(2.0, 7.2, 0.50, 0.65, 0.48), n_s=44, n_u=18, z_base=-1.45, name="herta_btr")
    flat = clip_flat_back_mm(union_all([core, star, gem, mirror_x_union(bow_r + tail_r)]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=96.0, r_vert=None,
        bridges=[(-16.0, -2.0, 10.4, 2.6, 9.0, "y"), (16.0, -2.0, 10.4, 2.6, 9.0, "y")],
        max_edge_mm=2.0,
    )


# ===========================================================================
# C003 — PHAINON (Amphoreus)
# ===========================================================================
def c003_h01_curved_sunburst_shoulder_pauldron() -> mf.Manifold:
    """Phainon's Curved Amphoreus Sun-Burst Shoulder Pauldron (`107 x 93 mm` arc, 2-axis shoulder curve!)."""
    sh_L_out = np.array([[-1.2, 46.0], [-28.0, 38.0], [-54.0, 12.0], [-48.0, -24.0], [-22.0, -40.0], [0.0, -46.0]])
    sh_L_in = np.array([[-0.8, 36.0], [-22.0, 29.0], [-43.0, 9.0], [-38.0, -19.0], [-17.0, -32.0], [0.0, -36.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(sh_L_in), mirror_loop_L_to_R(sh_L_out), prof_concave_fluted_band(2.2, 8.8, 9.2, 5.8), n_s=150, n_u=30, z_base=-1.6, name="ph_prim")
    mid = 0.55 * sh_L_in + 0.45 * sh_L_out
    plate = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 4.0 + 2.6 * np.power(np.maximum(0.0, 4.0 * u * (1.0 - u)), 0.55), n_s=72, n_u=28, z_base=-1.6, name="ph_pbase")
    sun = make_radial_star_mm(0.0, 4.0, 12, 34.0, 24.0, 14.0, z_base=2.0, z_skirt=5.2, z_valley=7.6, z_apex=12.4, phase_deg=90.0, name="ph_psun")
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 11.0, 14.5, 8.4, 11.2, 5.4, 7.2, z_base=2.4, z_skirt=6.0, z_ridge=11.6, z_groove=7.8, name="ph_pbez")
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 5.2, 7.0, z_base=5.0, z_girdle=9.2, z_apex=13.4, name="ph_pgem")
    keel_L = np.array([[-1.2, -10.0], [-4.8, -24.0], [-1.0, -42.0]])
    keel = build_sculpted_ribbon_mm(keel_L, mirror_x(keel_L), prof_baroque_keel(4.2, 10.6, 0.50, 0.65, 0.55), n_s=44, n_u=18, z_base=2.0, name="ph_pkeel")
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(34.0, 22.0, 3.0, 3.0, z_base=2.0, z_foot=6.8, z_peak=10.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(42.0, -8.0, 3.0, 3.0, z_base=2.0, z_foot=6.8, z_peak=10.2, n_ang=20, n_rad=7),
        make_domed_bead_mm(22.0, -30.0, 2.8, 2.8, z_base=2.0, z_foot=6.6, z_peak=9.8, n_ang=18, n_rad=6),
    ]))
    flat = clip_flat_back_mm(union_all([rim, plate, sun, bez, gem, keel, rivs]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=62.0, r_vert=128.0,
        bridges=[(-26.0, 6.0, 14.0, 3.0, 12.0, "y"), (26.0, 6.0, 14.0, 3.0, 12.0, "y")],
        max_edge_mm=2.0,
    )


def c003_h02_laurel_sun_chest_cape_clasp() -> mf.Manifold:
    """Phainon's Laurel-Sun Chest Cape Clasp (`98 x 49 mm`, flat Z=0)."""
    sun = make_radial_star_mm(0.0, 0.0, 12, 24.5, 17.5, 10.5, z_base=-1.2, z_skirt=2.8, z_valley=5.8, z_apex=10.4, phase_deg=90.0, name="ph_csun")
    r_in, r_out = _circle_ring(10.0, 14.8, n=64)
    ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(2.0, 8.6, 9.0, 6.0), n_u=24, z_base=-1.2, name="ph_cring")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 8.4, z_base=2.6, z_girdle=7.4, z_apex=11.6, name="ph_cgem")
    bar_L_in = np.array([[-10.0, -5.0], [-28.0, -2.0], [-48.0, 6.0]])
    bar_L_out = np.array([[-10.0, 4.0], [-28.0, 7.5], [-49.0, 14.0]])
    bar_L = build_sculpted_ribbon_mm(bar_L_in, bar_L_out, prof_concave_fluted_band(2.0, 7.6, 8.0, 5.0), n_s=64, n_u=22, z_base=-1.4, name="ph_cbarL")
    leaf_u = build_laurel_leaf_blade(length_mm=24.0, width_mm=9.6, z_peak=7.6)
    leaves_r = []
    for x0, y0, ang, sc in [(16.0, 3.0, -52.0, 0.96), (28.0, 5.5, -62.0, 0.88), (18.0, 0.5, -118.0, 0.86), (31.0, 3.0, -110.0, 0.78)]:
        leaves_r.append(leaf_u.scale([sc, sc, 1.0]).rotate([0.0, 0.0, ang]).translate([x0, y0, 0.0]))
    spear_r = _faceted_radial_spike(18.0, 49.0, 6.0, base_half_w=5.0, z_thick=6.2, z_peak=8.6)
    wing_r = union_all([bar_L.mirror([1.0, 0.0, 0.0]), spear_r] + leaves_r)
    m = clip_flat_back_mm(union_all([sun, ring, gem, mirror_x_union(wing_r)]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(-22.0, 2.0, 6.2), (22.0, 2.0, 6.2)])


def c003_h03_curved_greave_bracer_crest() -> mf.Manifold:
    """Phainon's Curved Greave / Bracer Armor Crest Plate (`79 x 102 mm` arc, limb-contoured!)."""
    gL_out = np.array([[-1.0, 51.0], [-24.0, 38.0], [-39.0, 8.0], [-34.0, -26.0], [-16.0, -44.0], [0.0, -51.0]])
    gL_in = np.array([[-0.8, 41.0], [-18.0, 30.0], [-30.0, 6.0], [-26.0, -20.0], [-12.0, -35.0], [0.0, -41.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(gL_in), mirror_loop_L_to_R(gL_out), prof_concave_fluted_band(2.2, 8.4, 8.8, 5.4), n_s=150, n_u=28, z_base=-1.6, name="ph_grim")
    mid = 0.55 * gL_in + 0.45 * gL_out
    plate = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 3.8 + 2.0 * np.power(np.maximum(0.0, 4.0 * u * (1.0 - u)), 0.55), n_s=72, n_u=26, z_base=-1.6, name="ph_gbase")
    sp_L = np.array([[-1.0, 44.0], [-6.8, 12.0], [-5.2, -18.0], [-1.0, -44.0]])
    spine = build_sculpted_ribbon_mm(sp_L, mirror_x(sp_L), prof_baroque_keel(3.6, 10.6, 0.50, 0.65, 0.55), n_s=72, n_u=22, z_base=1.8, name="ph_gsp")
    star = make_orthogonal_4pt_star_mm(0.0, 6.0, 22.0, 26.0, 22.0, 6.8, 6.8, z_base=2.0, z_skirt=5.0, z_valley=7.2, z_apex=11.4, name="ph_gst")
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 6.0, 9.2, z_base=4.8, z_girdle=8.8, z_apex=12.6, name="ph_ggem")
    flat = clip_flat_back_mm(union_all([rim, plate, spine, star, gem]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=46.0, r_vert=None,
        bridges=[(0.0, 22.0, 14.0, 3.0, 11.0, "x"), (0.0, -22.0, 14.0, 3.0, 11.0, "x")],
        max_edge_mm=2.0,
    )


def c003_h04_curved_back_solar_cape_medallion() -> mf.Manifold:
    """Phainon's Curved Back-Cape Amphoreus Solar Shield Medallion (`96 x 72 mm` arc, upper-back curved!)."""
    a = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    disc_o = np.column_stack([34.0 * np.cos(a), 34.0 * np.sin(a)])
    disc = _beveled_plaque(disc_o, z_thick=7.4, bevel=2.2, recess_inset=6.0, z_recess=5.0, name="ph_bdisc")
    sun = make_radial_star_mm(0.0, 0.0, 16, 28.5, 22.0, 12.5, z_base=2.0, z_skirt=5.0, z_valley=6.8, z_apex=10.8, name="ph_bsun")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.8, 14.5, 8.2, 11.2, 5.2, 7.2, z_base=2.4, z_skirt=5.6, z_ridge=10.4, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 6.8, z_base=4.4, z_girdle=8.4, z_apex=12.2)
    # Sweeping Amphoreus cape-wing armor brackets flanking the sun disc
    w_in = np.array([[26.0, -10.0], [40.0, -4.0], [48.0, 12.0]])
    w_out = np.array([[26.0, 4.0], [42.0, 10.0], [50.0, 22.0]])
    wing_r = build_sculpted_ribbon_mm(w_in, w_out, prof_acanthus_blade(2.0, 2.0, 8.2, 0.45), n_s=48, n_u=22, z_base=-1.4, name="ph_bwr")
    flat = clip_flat_back_mm(union_all([disc, sun, bez, gem, mirror_x_union(wing_r)]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=118.0, r_vert=None,
        bridges=[(-24.0, 0.0, 14.0, 3.0, 11.0, "y"), (24.0, 0.0, 14.0, 3.0, 11.0, "y")],
        max_edge_mm=2.0,
    )


# ===========================================================================
# C004 — AVENTURINE (Ten Stonehearts — Penacony)
# ===========================================================================
def c004_h01_curved_spade_sunglasses() -> mf.Manifold:
    """Aventurine's Curved Face-Contoured Spade-Frame Sunglasses (`136 x 39 mm` curved, `IPD=64 mm`!)."""
    ipd_half = 32.0
    outer_r = _subdiv_poly(np.array([
        [ipd_half - 23.0, 12.0], [ipd_half - 8.0, 19.5], [ipd_half + 18.0, 18.5],
        [ipd_half + 25.5, 6.5], [ipd_half + 20.5, -13.5], [ipd_half + 2.0, -19.0],
        [ipd_half - 16.5, -14.0], [ipd_half - 24.0, -1.0],
    ], dtype=np.float64), max_edge=2.6)
    inner_r = _offset_inward(outer_r, 5.2)
    frame_r = make_beveled_frame_ring(outer_r, 0.5 * (outer_r + inner_r), inner_r, z_base=0.0, z_outer_lip=2.2, z_ridge=6.2, z_inner_lip=2.2, name="av_frame")
    wing_r = _chamfered_box(22.0, 13.0, 5.4, bevel=0.95, cx=64.0, cy=8.0, z0=0.0)
    spade_temple = _beveled_plaque(_spade_poly(5.6, 6.8, cy=8.0) + np.array([62.0, 0.0]), z_thick=7.4, bevel=0.85, name="av_tspade")
    brow = _chamfered_box(36.0, 4.6, 5.8, bevel=0.85, cx=0.0, cy=14.5, z0=0.0)
    nose = _chamfered_box(24.0, 4.4, 5.2, bevel=0.80, cx=0.0, cy=4.5, z0=0.0)
    c_gem = make_faceted_diamond_gem_mm(0.0, 14.5, 3.2, 4.2, z_base=2.2, z_girdle=5.2, z_apex=7.6, name="av_ngem")
    br_r = _make_clean_underside_bridge(65.5, 8.0, tun_w=12.0, tun_h=2.8, length=9.5, axis="y", base_embed=1.5)
    flat = clip_flat_back_mm(union_all([mirror_x_union(frame_r + wing_r + spade_temple), brow, nose, c_gem]))
    return apply_mw99_dome_wrap(flat + mirror_x_union(br_r), r_horiz=79.0, r_vert=132.0, bridges=None, max_edge_mm=2.0)


def c004_h02_roulette_spade_chest_brooch() -> mf.Manifold:
    """Aventurine's Penacony Roulette / Spade Chest Brooch (`65 x 65 mm`, flat Z=0)."""
    p_in, p_out = _circle_ring(24.5, 32.5, n=96)
    outer_ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 8.0, 8.4, 5.2), n_u=28, z_base=-1.4, name="av_rring")
    inner_disc = mf.Manifold.cylinder(4.8, 26.0, 26.0, circular_segments=64).translate([0.0, 0.0, -0.4])
    beads = [
        make_domed_bead_mm(28.5 * math.cos(k * math.pi / 6.0), 28.5 * math.sin(k * math.pi / 6.0), 2.1, 2.1, z_base=2.0, z_foot=6.4, z_peak=9.2, n_ang=18, n_rad=6)
        for k in range(12)
    ]
    spokes = [
        _beveled_bar_2d((8.0 * math.cos(k * math.pi / 4.0), 8.0 * math.sin(k * math.pi / 4.0)),
                        (25.5 * math.cos(k * math.pi / 4.0), 25.5 * math.sin(k * math.pi / 4.0)),
                        width=3.2, z_thick=6.4, bevel=0.55)
        for k in range(8)
    ]
    r2_in, r2_out = _circle_ring(16.0, 19.2, n=64)
    inner_ring = build_closed_ring_ribbon_mm(r2_in, r2_out, prof_baroque_keel(3.6, 7.6, 0.50, 0.65, 0.45), n_u=20, z_base=1.8, name="av_r2")
    spade = _beveled_plaque(_subdiv_poly(_spade_poly(15.5, 19.0, cy=0.5), max_edge=2.0), z_thick=9.2, bevel=1.8, name="av_rspade")
    spade_gem = make_faceted_diamond_gem_mm(0.0, 1.5, 5.2, 7.6, z_base=4.2, z_girdle=8.4, z_apex=11.4, name="av_rgem")
    m = clip_flat_back_mm(union_all([outer_ring, inner_disc, inner_ring, spade, spade_gem] + beads + spokes))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def c004_h03_curved_poker_suit_cufflink_clasp() -> mf.Manifold:
    """Aventurine's Curved Double-Layered Poker-Suit Wrist / Cufflink Clasp (`66 x 32 mm` arc, wrist-curved!)."""
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, 16.0), (26.0, 16.0), (34.0, 9.5), (34.0, -9.5), (26.0, -16.0), (0.0, -16.0)
    ]), max_edge=2.4)
    tier1 = _beveled_plaque(outer, z_thick=5.6, bevel=1.3, name="av_ct1")
    tier2 = _beveled_plaque(_offset_inward(outer, 4.2), z_thick=7.6, bevel=1.2, recess_inset=3.0, z_recess=6.0, name="av_ct2")
    spade = _beveled_plaque(_spade_poly(7.8, 9.2, cy=0.0), z_thick=9.2, bevel=1.0, name="av_csp")
    flank_r = union_all([
        make_faceted_diamond_gem_mm(18.5, 0.0, 5.2, 6.8, z_base=3.0, z_girdle=7.4, z_apex=9.8),
        make_domed_bead_mm(27.5, 8.5, 2.0, 2.0, z_base=2.0, z_foot=5.2, z_peak=7.2, n_ang=16, n_rad=5),
        make_domed_bead_mm(27.5, -8.5, 2.0, 2.0, z_base=2.0, z_foot=5.2, z_peak=7.2, n_ang=16, n_rad=5),
    ])
    flat = clip_flat_back_mm(tier1 + tier2 + spade + mirror_x_union(flank_r))
    return apply_mw99_dome_wrap(
        flat, r_horiz=38.0, r_vert=None,
        bridges=[(-18.0, 0.0, 10.4, 2.6, 10.0, "y"), (18.0, 0.0, 10.4, 2.6, 10.0, "y")],
        max_edge_mm=1.8,
    )


def c004_h04_stoneheart_casino_chip_medallion() -> mf.Manifold:
    """Aventurine's Ten Stonehearts Bargaining Chip & Emerald-Diamond Waist Medallion (`84 x 84 mm`, flat Z=0)."""
    # Notched high-roller casino chip border with 8 alternating edge strips + raised Stoneheart diamond bezel!
    a = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    rad = 42.0 * (0.96 + 0.04 * np.cos(8.0 * a))
    chip_o = _ccw(np.column_stack([rad * np.cos(a), rad * np.sin(a)]))
    body = _beveled_plaque(chip_o, z_thick=8.4, bevel=2.0, recess_inset=7.5, z_recess=5.4, name="av_chip")
    # 8 radial chip inlay bars + inner diamond-stepped Stoneheart bezel + proud emerald keystone!
    inlays = [
        _chamfered_box(9.6, 4.4, 2.6, bevel=0.55, cx=31.5, cy=0.0, z0=6.4).rotate([0.0, 0.0, k * 45.0])
        for k in range(8)
    ]
    r_in, r_out = _circle_ring(22.5, 26.8, n=72)
    ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(4.2, 9.2, 0.50, 0.65, 0.50), n_u=20, z_base=2.0, name="av_chring")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 16.5, 21.0, 12.8, 16.4, 8.2, 10.8, z_base=2.2, z_skirt=5.4, z_ridge=10.2, z_groove=6.2, name="av_chbez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.8, 10.4, z_base=4.4, z_girdle=8.4, z_apex=12.4, name="av_chgem")
    # 4 corner mini card-suit diamond pips
    pips = [
        make_faceted_diamond_gem_mm(17.5 * math.cos(k * math.pi / 2.0 + math.pi / 4.0), 17.5 * math.sin(k * math.pi / 2.0 + math.pi / 4.0), 3.6, 3.6, z_base=3.0, z_girdle=6.6, z_apex=9.2)
        for k in range(4)
    ]
    m = clip_flat_back_mm(union_all([body, ring, bez, gem] + inlays + pips))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C005 — SUNDAY (Penacony — Harmony)
# ===========================================================================
def c005_h01_floating_thorn_ring_halo() -> mf.Manifold:
    """Sunday's Floating Thorn-Ring Harmony Halo (`158 mm`, `Ø3.25 mm` clear-rod socket, 1 island!)."""
    R = 79.0
    z_t = 4.8
    c_v = _beveled_bar_2d((0.0, -0.66 * R), (0.0, 0.66 * R), width=4.6, z_thick=z_t, bevel=0.7)
    c_h = _beveled_bar_2d((-0.66 * R, 0.0), (0.66 * R, 0.0), width=4.4, z_thick=z_t, bevel=0.7)
    a = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    e_out = np.column_stack([18.0 * np.cos(a), 10.5 * np.sin(a) * (1.0 - 0.16 * np.abs(np.cos(a)))])
    e_in = np.column_stack([12.4 * np.cos(a), 6.4 * np.sin(a) * (1.0 - 0.16 * np.abs(np.cos(a)))])
    eye_ring = build_closed_ring_ribbon_mm(e_in, e_out, prof_baroque_keel(1.8, z_t + 1.0, 0.50, 0.65, 0.55), n_u=20, z_base=-0.4, name="sun_eye")
    iris = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 7.8, z_base=0.0, z_girdle=z_t - 0.3, z_apex=z_t + 1.8, name="sun_iris")
    return build_floating_halo_rig(
        outer_dia_mm=158.0,
        style="thorn_ring",
        z_thick=z_t,
        mount_style="rod_socket",
        rod_dia_mm=3.25,
        custom_elements=[c_v, c_h, eye_ring, iris],
    )


def c005_h02_curved_wing_ear_cuff() -> mf.Manifold:
    """Sunday's Curved Feathered Seraphim Wing Ear-Cuff (`42 x 74 mm` arc, behind-ear contoured!)."""
    plumes = [
        (np.array([[-8.0, -24.0], [-4.0, 0.0], [6.0, 24.0], [18.0, 38.0]]),
         np.array([[-16.0, -20.0], [-14.0, 6.0], [-5.0, 28.0], [12.0, 40.0]]), 8.4),
        (np.array([[-6.0, -22.0], [2.0, -4.0], [14.0, 14.0], [24.0, 24.0]]),
         np.array([[-11.0, -18.0], [-6.0, 2.0], [5.0, 19.0], [19.0, 27.0]]), 7.8),
        (np.array([[-4.0, -24.0], [6.0, -11.0], [17.0, 2.0], [24.0, 10.0]]),
         np.array([[-8.0, -20.0], [0.0, -5.0], [10.0, 8.0], [19.0, 13.0]]), 7.2),
        (np.array([[-5.0, -26.0], [4.0, -20.0], [15.0, -12.0], [20.0, -5.0]]),
         np.array([[-9.0, -22.0], [0.0, -14.0], [10.0, -6.0], [16.0, -2.0]]), 6.6),
    ]
    parts = [
        build_sculpted_ribbon_mm(pL, pR, prof_acanthus_blade(1.8, 1.8, zp, 0.44), n_s=64, n_u=22, z_base=-1.4 - 0.02 * i, min_tip_w_mm=1.2, name=f"sun_wp{i}")
        for i, (pL, pR, zp) in enumerate(plumes)
    ]
    root_bez = make_beveled_diamond_bezel_mm(-8.0, -22.0, 8.8, 12.2, 6.4, 9.0, 3.8, 5.6, z_base=-1.4, z_skirt=2.8, z_ridge=8.6, z_groove=4.6, rot_deg=-15.0, name="sun_ebez")
    root_gem = make_faceted_diamond_gem_mm(-8.0, -22.0, 3.6, 5.4, z_base=3.0, z_girdle=6.2, z_apex=9.8, rot_deg=-15.0, name="sun_egem")
    parts.extend([root_bez, root_gem])
    flat = clip_flat_back_mm(union_all(parts))
    return apply_mw99_dome_wrap(
        flat, r_horiz=38.0, r_vert=None,
        bridges=[(-6.0, -14.0, 8.6, 2.4, 8.8, "y"), (2.0, 8.0, 8.6, 2.4, 8.8, "y")],
        max_edge_mm=1.8,
    )


def c005_h03_baroque_thorn_cross_collar_clasp() -> mf.Manifold:
    """Sunday's Baroque Thorn-Cross Collar Clasp (`62 x 78 mm`, flat Z=0)."""
    v_L = np.array([[-1.0, 39.0], [-7.5, 24.0], [-5.2, 6.0], [-5.2, -10.0], [-8.4, -26.0], [-1.0, -39.0]])
    v_arm = build_sculpted_ribbon_mm(v_L, mirror_x(v_L), prof_concave_fluted_band(2.0, 8.2, 8.2, 5.2), n_s=96, n_u=26, z_base=-1.6, min_tip_w_mm=1.2, name="sun_xv")
    h_T = np.array([[-31.0, 6.0], [-18.0, 12.2], [-6.0, 9.8], [6.0, 9.8], [18.0, 12.2], [31.0, 6.0]])
    h_B = np.array([[-31.0, 6.0], [-18.0, -0.2], [-6.0, 2.2], [6.0, 2.2], [18.0, -0.2], [31.0, 6.0]])
    h_arm = build_sculpted_ribbon_mm(h_B, h_T, prof_concave_fluted_band(2.0, 8.0, 8.0, 5.0), n_s=88, n_u=24, z_base=-1.63, min_tip_w_mm=1.2, name="sun_xh")
    r_in, r_out = _circle_ring(13.5, 17.5, n=64, cx=0.0, cy=6.0)
    halo_r = build_closed_ring_ribbon_mm(r_in, r_out, prof_baroque_keel(2.0, 7.8, 0.50, 0.65, 0.55), n_u=22, z_base=-1.4, name="sun_xhr")
    thorns = [_faceted_radial_spike(14.5, 27.0, deg, base_half_w=3.2, z_thick=6.4, z_peak=8.4).translate([0.0, 6.0, 0.0]) for deg in (45.0, 135.0, 225.0, 315.0)]
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 10.8, 13.8, 8.2, 10.6, 5.2, 6.8, z_base=-1.2, z_skirt=3.4, z_ridge=9.8, z_groove=5.0, name="sun_xbez")
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 4.8, 6.4, z_base=3.4, z_girdle=7.4, z_apex=11.6, name="sun_xgem")
    m = clip_flat_back_mm(union_all([v_arm, h_arm, halo_r, bez, gem] + thorns))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 6.0, 8.2)])


def c005_h04_curved_choir_shoulder_mantle_clasp() -> mf.Manifold:
    """Sunday's Curved Pierced Cathedral Choir Shoulder Mantle Clasp (`116 x 78 mm` arc, shoulder-contoured!)."""
    # Pierced gothic cathedral mantle rim + feathered seraphic arch trusses + raised Harmony cross & eye-diamond!
    mL_out = np.array([[-1.0, 39.0], [-34.0, 32.0], [-58.0, 10.0], [-50.0, -24.0], [-24.0, -36.0], [0.0, -39.0]])
    mL_in = np.array([[-0.8, 30.0], [-26.0, 24.0], [-46.0, 8.0], [-39.0, -18.0], [-18.0, -28.0], [0.0, -30.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(mL_in), mirror_loop_L_to_R(mL_out), prof_concave_fluted_band(2.2, 8.8, 9.2, 5.6), n_s=144, n_u=28, z_base=-1.6, name="sun_mrim")
    # Sweeping pierced seraphim wing ribs bridging the central cross to the outer cathedral rim (real openwork!)
    w1_in = np.array([[10.0, 4.0], [30.0, 14.0], [50.0, 16.0]])
    w1_out = np.array([[10.0, 13.0], [31.0, 23.0], [53.0, 21.0]])
    w2_in = np.array([[12.0, -6.0], [32.0, -2.0], [49.0, -4.0]])
    w2_out = np.array([[12.0, 3.0], [33.0, 7.0], [51.0, 4.5]])
    w3_in = np.array([[10.0, -18.0], [28.0, -22.0], [44.0, -22.0]])
    w3_out = np.array([[10.0, -10.0], [29.0, -13.0], [46.0, -13.5]])
    wings_r = union_all([
        build_sculpted_ribbon_mm(w1_in, w1_out, prof_acanthus_blade(2.0, 2.0, 8.8, 0.45), n_s=48, n_u=20, z_base=-1.4, name="sun_mw1"),
        build_sculpted_ribbon_mm(w2_in, w2_out, prof_acanthus_blade(2.0, 2.0, 8.4, 0.45), n_s=48, n_u=20, z_base=-1.43, name="sun_mw2"),
        build_sculpted_ribbon_mm(w3_in, w3_out, prof_acanthus_blade(2.0, 2.0, 7.8, 0.45), n_s=44, n_u=18, z_base=-1.46, name="sun_mw3"),
        make_domed_bead_mm(46.0, -14.0, 3.0, 3.0, z_base=0.0, z_foot=5.4, z_peak=9.6, n_ang=20, n_rad=7),
        make_domed_bead_mm(28.0, 27.0, 2.8, 2.8, z_base=0.0, z_foot=5.4, z_peak=9.4, n_ang=18, n_rad=6),
    ])
    # Bold cathedral cross spanning top-to-bottom rim + central beveled diamond bezel & gem
    v_bar = _beveled_bar_2d((0.0, -35.0), (0.0, 35.0), width=11.0, z_thick=8.2, bevel=1.4, z_base=-1.2)
    h_bar = _beveled_bar_2d((-52.0, 1.0), (52.0, 1.0), width=10.5, z_thick=8.0, bevel=1.4, z_base=-1.25)
    bez = make_beveled_diamond_bezel_mm(0.0, 1.0, 15.0, 20.5, 11.4, 15.8, 7.2, 10.2, z_base=-1.2, z_skirt=3.8, z_ridge=10.8, z_groove=6.0, name="sun_mbez")
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 6.8, 9.6, z_base=3.8, z_girdle=8.6, z_apex=13.2, name="sun_mgem")
    flat = clip_flat_back_mm(union_all([rim, mirror_x_union(wings_r), v_bar, h_bar, bez, gem]))
    # Compact underside bridges tucked strictly behind the solid horizontal cathedral cross-bar!
    br_l = _make_clean_underside_bridge(-32.0, 1.0, tun_w=10.4, tun_h=2.8, length=8.6, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(32.0, 1.0, tun_w=10.4, tun_h=2.8, length=8.6, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br_l + br_r, r_horiz=68.0, r_vert=132.0, bridges=None, max_edge_mm=1.8)


def c005_p05_curved_cathedral_waist_buckle() -> mf.Manifold:
    """Sunday's Curved Cathedral Sash Armor Belt Buckle (`112 x 58 mm` arc, waist-contoured!)."""
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, 29.0), (42.0, 26.0), (56.0, 14.0), (56.0, -14.0), (42.0, -26.0), (0.0, -29.0)
    ]), max_edge=2.8)
    body = _beveled_plaque(outer, z_thick=7.4, bevel=1.8, recess_inset=5.8, z_recess=5.0, name="sun_wb")
    s_l = _beveled_slot_cutter(7.2, 32.0, 0.0, 7.4, flare=0.9, cx=-34.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.2, 32.0, 0.0, 7.4, flare=0.9, cx=34.0, cy=0.0)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 19.5, 23.0, 23.0, 6.2, 6.2, z_base=2.2, z_skirt=5.4, z_valley=7.6, z_apex=10.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 8.8, z_base=4.2, z_girdle=8.4, z_apex=11.8)
    flat = clip_flat_back_mm((body - (s_l + s_r)) + cross + gem)
    return apply_mw99_dome_wrap(flat, r_horiz=110.0, r_vert=None, bridges=None, max_edge_mm=2.2)


# ===========================================================================
# C006 — ROBIN (Penacony — Harmony)
# ===========================================================================
def c006_h01_floating_musical_celestial_halo() -> mf.Manifold:
    """Robin's Floating Musical-Ring Celestial Halo (`148 mm`, `Ø3.25 mm` clear-rod socket, 1 island!)."""
    R = 74.0
    z_t = 4.8
    w_in = np.array([[6.0, 0.80 * R], [15.0, 0.86 * R], [25.5, 0.96 * R]])
    w_out = np.array([[6.0, 0.87 * R], [17.0, 0.94 * R], [27.5, 1.00 * R]])
    wing_r = clip_flat_back_mm(build_sculpted_ribbon_mm(w_in, w_out, prof_acanthus_blade(1.6, 1.6, z_t + 1.0, 0.46), n_s=44, n_u=18, z_base=-0.6, min_tip_w_mm=1.2, name="rob_hw"))
    dia_e = make_beveled_diamond_bezel_mm(0.89 * R, 0.0, 5.6, 7.6, 3.8, 5.4, 2.2, 3.0, z_base=0.0, z_skirt=2.2, z_ridge=z_t + 1.0, z_groove=z_t - 0.6)
    return build_floating_halo_rig(
        outer_dia_mm=148.0,
        style="musical_ring",
        z_thick=z_t,
        mount_style="rod_socket",
        rod_dia_mm=3.25,
        custom_elements=[mirror_x_union(wing_r), mirror_x_union(dia_e)],
    )


def c006_h02_curved_treble_wing_hair_ornament() -> mf.Manifold:
    """Robin's Curved Treble-Clef Wing Hair Ornament (`64 x 46 mm` arc, directly matching C006 tile 2!)."""
    w1_in = np.array([[-18.0, -4.0], [0.0, 2.0], [18.0, 12.0], [31.0, 21.0]])
    w1_out = np.array([[-20.0, 6.0], [-2.0, 13.0], [18.0, 22.0], [33.0, 26.0]])
    w2_in = np.array([[-14.0, -10.0], [4.0, -6.0], [20.0, 2.0], [28.0, 8.0]])
    w2_out = np.array([[-16.0, -3.0], [2.0, 2.0], [18.0, 10.0], [29.0, 12.5]])
    ang = np.linspace(math.radians(-125.0), math.radians(125.0), 11)
    cL, cR = [], []
    for a in ang:
        s = abs(a) / math.radians(125.0)
        hw = 3.6 * (1.0 - 0.65 * s) + 1.0
        th = math.pi + a
        cL.append([-12.0 + (14.5 - hw) * math.cos(th), (14.5 - hw) * math.sin(th)])
        cR.append([-12.0 + (14.5 + hw) * math.cos(th), (14.5 + hw) * math.sin(th)])
    cresc = build_sculpted_ribbon_mm(cL, cR, prof_baroque_keel(2.0, 8.2, 0.50, 0.65, 0.55), n_s=64, n_u=22, z_base=-1.4, min_tip_w_mm=1.2, name="rob_hcresc")
    clef_stem = _beveled_bar_2d((-12.0, -17.0), (-12.0, 18.0), width=3.8, z_thick=7.4, bevel=0.7)
    note_head = make_domed_bead_mm(-15.5, -16.0, 4.4, 3.6, z_base=0.0, z_foot=3.2, z_peak=8.2, n_ang=22, n_rad=8)
    star = make_orthogonal_4pt_star_mm(-12.0, 2.0, 9.5, 13.0, 11.0, 3.2, 3.2, z_base=0.0, z_skirt=2.8, z_valley=5.6, z_apex=9.8, name="rob_hst")
    gem = make_faceted_diamond_gem_mm(-12.0, 2.0, 3.6, 5.2, z_base=3.0, z_girdle=7.0, z_apex=10.8, name="rob_hgem")
    parts = [
        build_sculpted_ribbon_mm(w1_in, w1_out, prof_acanthus_blade(1.8, 1.8, 7.8, 0.45), n_s=64, n_u=22, z_base=-1.5, name="rob_hw1"),
        build_sculpted_ribbon_mm(w2_in, w2_out, prof_acanthus_blade(1.8, 1.8, 7.0, 0.45), n_s=56, n_u=20, z_base=-1.53, name="rob_hw2"),
        cresc, clef_stem, note_head, star, gem,
    ]
    flat = clip_flat_back_mm(union_all(parts))
    return apply_mw99_dome_wrap(
        flat, r_horiz=82.0, r_vert=135.0,
        bridges=[(-10.0, 0.0, 10.4, 2.6, 9.2, "y"), (12.0, 8.0, 10.4, 2.6, 8.6, "y")],
        max_edge_mm=2.0,
    )


def c006_h03_curved_pearl_bezel_chest_brooch() -> mf.Manifold:
    """Robin's Curved Pearl-Bezel Musical Chest Bow Brooch (`92 x 58 mm` arc, matching C006 tile 2!)."""
    r_in, r_out = _circle_ring(16.5, 22.8, n=76)
    ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(2.0, 8.2, 8.6, 5.4), n_u=26, z_base=-1.4, name="rob_mring")
    disc = mf.Manifold.cylinder(4.8, 18.2, 18.2, circular_segments=56).translate([0.0, 0.0, -0.4])
    pearls = [
        make_domed_bead_mm(19.6 * math.cos(k * math.pi / 6.0), 19.6 * math.sin(k * math.pi / 6.0), 2.5, 2.5, z_base=2.0, z_foot=6.4, z_peak=9.4, n_ang=18, n_rad=6)
        for k in range(12)
    ]
    clef_in = np.array([[-1.5, -15.0], [-5.5, -6.0], [5.5, 4.0], [-3.0, 14.0], [2.5, 20.0]])
    clef_out = np.array([[2.5, -15.0], [-1.5, -6.0], [9.5, 4.0], [1.5, 14.0], [6.5, 20.0]])
    clef = build_sculpted_ribbon_mm(clef_in, clef_out, prof_baroque_keel(4.0, 9.6, 0.50, 0.65, 0.45), n_s=64, n_u=20, z_base=2.0, name="rob_clef")
    core_gem = make_faceted_diamond_gem_mm(0.0, -2.0, 5.4, 7.6, z_base=3.0, z_girdle=7.2, z_apex=10.8, name="rob_mgem")
    bw_in = np.array([[18.0, -6.0], [32.0, -4.0], [43.0, 6.0]])
    bw_out = np.array([[18.0, 6.0], [34.0, 10.0], [45.0, 16.0]])
    bw_lo_in = np.array([[17.0, -12.0], [30.0, -14.0], [40.0, -8.0]])
    bw_lo_out = np.array([[17.0, -5.0], [31.0, -7.0], [42.0, -2.0]])
    wing_r = union_all([
        build_sculpted_ribbon_mm(bw_in, bw_out, prof_acanthus_blade(2.0, 2.0, 8.0, 0.45), n_s=52, n_u=22, z_base=-1.4, name="rob_bw1"),
        build_sculpted_ribbon_mm(bw_lo_in, bw_lo_out, prof_acanthus_blade(1.8, 1.8, 7.2, 0.45), n_s=44, n_u=20, z_base=-1.43, name="rob_bw2"),
    ])
    top_star = make_orthogonal_4pt_star_mm(0.0, 25.0, 7.5, 10.5, 7.5, 2.6, 2.6, z_base=-0.8, z_skirt=2.4, z_valley=5.4, z_apex=9.2)
    flat = clip_flat_back_mm(union_all([ring, disc, clef, core_gem, top_star, mirror_x_union(wing_r)] + pearls))
    return apply_mw99_dome_wrap(
        flat, r_horiz=114.0, r_vert=None,
        bridges=[(-26.0, 0.0, 10.4, 2.6, 9.6, "y"), (26.0, 0.0, 10.4, 2.6, 9.6, "y")],
        max_edge_mm=2.0,
    )


def c006_h04_curved_angel_wing_back_bow_clasp() -> mf.Manifold:
    """Robin's Curved Angel-Wing Back-Dress Bow Clasp (`124 x 72 mm` arc, waist/back contoured!)."""
    # Sweeping double-tier celestial angel-wing ribbon frame cradling an 8-point Harmony star disc!
    a = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
    disc_o = np.column_stack([26.0 * np.cos(a), 26.0 * np.sin(a)])
    disc = _beveled_plaque(disc_o, z_thick=7.4, bevel=2.0, recess_inset=5.2, z_recess=5.0, name="rob_bdisc")
    star = make_radial_star_mm(0.0, 0.0, 8, 22.5, 16.5, 8.8, z_base=2.0, z_skirt=5.0, z_valley=6.8, z_apex=10.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 8.2, z_base=4.0, z_girdle=8.2, z_apex=11.8)
    w1_in = np.array([[20.0, -4.0], [40.0, 4.0], [58.0, 20.0]])
    w1_out = np.array([[20.0, 10.0], [42.0, 18.0], [62.0, 32.0]])
    w2_in = np.array([[18.0, -16.0], [38.0, -14.0], [54.0, -2.0]])
    w2_out = np.array([[18.0, -4.0], [38.0, -2.0], [56.0, 8.0]])
    w3_in = np.array([[14.0, -24.0], [30.0, -30.0], [44.0, -26.0]])
    w3_out = np.array([[14.0, -15.0], [32.0, -20.0], [46.0, -17.0]])
    wing_r = union_all([
        build_sculpted_ribbon_mm(w1_in, w1_out, prof_acanthus_blade(2.0, 2.0, 8.6, 0.44), n_s=56, n_u=22, z_base=-1.4, name="rob_abw1"),
        build_sculpted_ribbon_mm(w2_in, w2_out, prof_acanthus_blade(1.9, 1.9, 7.8, 0.45), n_s=52, n_u=20, z_base=-1.45, name="rob_abw2"),
        build_sculpted_ribbon_mm(w3_in, w3_out, prof_acanthus_blade(1.8, 1.8, 7.2, 0.46), n_s=44, n_u=18, z_base=-1.50, name="rob_abw3"),
    ])
    flat = clip_flat_back_mm(union_all([disc, star, gem, mirror_x_union(wing_r)]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=110.0, r_vert=None,
        bridges=[(-32.0, 0.0, 12.0, 2.8, 10.0, "y"), (32.0, 0.0, 12.0, 2.8, 10.0, "y")],
        max_edge_mm=2.2,
    )


def c006_p02_curved_crescent_wrist_clasp() -> mf.Manifold:
    """Robin's Curved Golden Crescent-Moon Wrist Clasp (`54 x 44 mm` arc, matching C006 tile 2!)."""
    ang = np.linspace(math.radians(-122.0), math.radians(122.0), 13)
    cL, cR = [], []
    for a in ang:
        s = abs(a) / math.radians(122.0)
        hw = 5.6 * (1.0 - 0.72 * (s ** 1.5)) + 1.2
        th = -0.5 * math.pi + a
        cL.append([(22.0 - hw) * math.cos(th), (22.0 - hw) * math.sin(th)])
        cR.append([(22.0 + hw) * math.cos(th), (22.0 + hw) * math.sin(th)])
    cresc = build_sculpted_ribbon_mm(cL, cR, prof_baroque_keel(1.8, 7.2, 0.50, 0.65, 0.60), n_s=64, n_u=22, z_base=-1.0, min_tip_w_mm=1.3, name="rob_wc")
    star = make_orthogonal_4pt_star_mm(0.0, -22.0, 8.4, 11.2, 9.0, 3.2, 3.2, z_base=-0.6, z_skirt=2.4, z_valley=5.0, z_apex=8.4)
    flat = clip_flat_back_mm(cresc + star)
    br = _make_clean_underside_bridge(0.0, -22.0, tun_w=8.4, tun_h=2.4, length=8.0, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br, r_horiz=38.0, r_vert=None, bridges=None, max_edge_mm=1.8)


def c006_p05_curved_harmonic_choker_yoke() -> mf.Manifold:
    """Robin's Curved Harmonic Pearl & Star Choker Collar (`98 x 44 mm` arc, neck-contoured!)."""
    bL_in = np.array([[-48.0, 12.0], [-24.0, 2.0], [0.0, -4.0]])
    bL_out = np.array([[-48.0, 20.0], [-24.0, 11.0], [0.0, 6.0]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 7.2, 7.6, 4.8), n_s=100, n_u=22, z_base=-1.4, name="rob_chk")
    star = make_radial_star_mm(0.0, -2.0, 8, 19.0, 13.5, 7.2, z_base=-1.0, z_skirt=2.8, z_valley=5.6, z_apex=9.8)
    pearls = mirror_x_union(union_all([
        make_domed_bead_mm(22.0, 6.0, 3.2, 3.2, z_base=0.0, z_foot=4.2, z_peak=8.2, n_ang=18, n_rad=6),
        make_domed_bead_mm(38.0, 12.5, 2.8, 2.8, z_base=0.0, z_foot=4.0, z_peak=7.6, n_ang=18, n_rad=6),
    ]))
    flat = clip_flat_back_mm(band + star + pearls)
    br_l = _make_clean_underside_bridge(-28.0, 7.0, tun_w=9.0, tun_h=2.4, length=7.4, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(28.0, 7.0, tun_w=9.0, tun_h=2.4, length=7.4, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br_l + br_r, r_horiz=68.0, r_vert=None, bridges=None, max_edge_mm=2.0)


# ===========================================================================
# C007 — FEIXIAO (Xianzhou Yaoqing)
# ===========================================================================
def c007_h01_curved_cloud_scroll_shoulder_pauldron() -> mf.Manifold:
    """Feixiao's Curved Xianzhou Cloud-Scroll Shoulder Pauldron (`106 x 89 mm` arc, 2-axis shoulder curve!)."""
    shL_out = np.array([[-1.2, 44.0], [-28.0, 38.0], [-54.0, 14.0], [-46.0, -24.0], [-20.0, -40.0], [0.0, -44.0]])
    shL_in = np.array([[-0.8, 35.0], [-21.0, 30.0], [-44.0, 10.0], [-36.0, -19.0], [-15.0, -32.0], [0.0, -35.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(shL_in), mirror_loop_L_to_R(shL_out), prof_concave_fluted_band(2.2, 8.6, 9.0, 5.6), n_s=148, n_u=28, z_base=-1.6, name="fx_prim")
    mid = 0.55 * shL_in + 0.45 * shL_out
    plate = build_sculpted_ribbon_mm(mid, mirror_x(mid), lambda s, u, w: 3.8 + 2.4 * np.power(np.maximum(0.0, 4.0 * u * (1.0 - u)), 0.55), n_s=72, n_u=26, z_base=-1.6, name="fx_pbase")
    cl_in = np.array([[6.0, 22.0], [22.0, 26.0], [36.0, 14.0], [28.0, 0.0], [14.0, -8.0]])
    cl_out = np.array([[6.0, 15.0], [20.0, 18.0], [29.0, 11.0], [22.0, 4.0], [14.0, -2.0]])
    cloud_r = build_sculpted_ribbon_mm(cl_in, cl_out, prof_baroque_keel(3.6, 9.4, 0.50, 0.65, 0.50), n_s=64, n_u=20, z_base=1.8, name="fx_pcl")
    keel_L = np.array([[-1.0, 38.0], [-7.2, 6.0], [-5.4, -22.0], [-1.0, -40.0]])
    keel = build_sculpted_ribbon_mm(keel_L, mirror_x(keel_L), prof_baroque_keel(3.8, 10.6, 0.50, 0.65, 0.55), n_s=68, n_u=22, z_base=2.0, name="fx_pk")
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 11.5, 16.5, 8.8, 12.8, 5.8, 8.4, z_base=2.4, z_skirt=5.6, z_ridge=11.0, z_groove=7.2, name="fx_pbez")
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 5.4, 8.0, z_base=4.8, z_girdle=8.8, z_apex=12.8, name="fx_pgem")
    flat = clip_flat_back_mm(union_all([rim, plate, mirror_x_union(cloud_r), keel, bez, gem]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=60.0, r_vert=122.0,
        bridges=[(-26.0, 4.0, 14.0, 3.0, 11.5, "y"), (26.0, 4.0, 14.0, 3.0, 11.5, "y")],
        max_edge_mm=2.0,
    )


def c007_h02_curved_waist_armor_lamellar_plaque() -> mf.Manifold:
    """Feixiao's Curved Waist-Armor Lamellar Plaque (`125 x 54 mm` arc, waist-contoured!)."""
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, 27.0), (24.0, 22.0), (54.0, 20.0), (64.0, 8.0), (60.0, -14.0), (36.0, -22.0), (14.0, -27.0), (0.0, -27.0)
    ]), max_edge=2.8)
    base = _beveled_plaque(outer, z_thick=6.2, bevel=1.8, recess_inset=5.2, z_recess=4.4, name="fx_wbase")
    wing_r = union_all([
        _chamfered_box(26.0, 5.2, 3.6, bevel=0.7, cx=38.0, cy=10.0, z0=3.8),
        _chamfered_box(28.0, 5.2, 3.6, bevel=0.7, cx=39.0, cy=0.0, z0=3.8),
        _chamfered_box(24.0, 5.2, 3.6, bevel=0.7, cx=36.0, cy=-10.0, z0=3.8),
        make_domed_bead_mm(54.0, 0.0, 3.2, 3.2, z_base=2.0, z_foot=5.8, z_peak=8.6, n_ang=20, n_rad=7),
    ])
    a8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    oct_o = np.column_stack([21.0 * np.cos(a8), 21.0 * np.sin(a8)])
    oct_m = _beveled_plaque(oct_o, z_thick=8.6, bevel=1.8, recess_inset=4.4, z_recess=6.0, name="fx_woct")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 8.4, 11.4, z_base=3.4, z_girdle=7.8, z_apex=11.4, name="fx_wgem")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 17.5, 19.5, 19.5, 5.0, 5.0, z_base=3.0, z_skirt=6.0, z_valley=7.6, z_apex=10.6)
    flat = clip_flat_back_mm(union_all([base, mirror_x_union(wing_r), oct_m, star, gem]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=106.0, r_vert=None,
        bridges=[(-40.0, 0.0, 14.0, 3.0, 11.0, "y"), (0.0, 0.0, 14.0, 3.0, 11.0, "y"), (40.0, 0.0, 14.0, 3.0, 11.0, "y")],
        max_edge_mm=2.0,
    )


def c007_h03_carved_jade_cloud_collar_clasp() -> mf.Manifold:
    """Feixiao's Carved Jade-Cloud Collar Clasp (`90 x 53 mm`, flat Z=0)."""
    c1_in = np.array([[8.0, 4.0], [20.0, 14.0], [34.0, 12.0], [37.0, -2.0], [26.0, -10.0], [18.0, -4.0]])
    c1_out = np.array([[8.0, 12.0], [22.0, 22.0], [40.0, 18.0], [43.0, -6.0], [28.0, -16.5], [16.0, -10.0]])
    c2_in = np.array([[9.0, -10.0], [20.0, -17.0], [31.0, -15.0]])
    c2_out = np.array([[9.0, -16.0], [22.0, -23.0], [35.0, -20.0]])
    vol_r = union_all([
        build_sculpted_ribbon_mm(c1_in, c1_out, prof_concave_fluted_band(2.0, 7.8, 8.2, 5.2), n_s=84, n_u=24, z_base=-1.5, name="fx_cv1"),
        build_sculpted_ribbon_mm(c2_in, c2_out, prof_baroque_keel(2.0, 7.2, 0.50, 0.65, 0.45), n_s=48, n_u=20, z_base=-1.53, name="fx_cv2"),
        _beveled_bar_2d((12.0, 4.0), (35.0, 4.0), width=4.4, z_thick=5.6, bevel=0.7),
        make_domed_bead_mm(26.0, 4.0, 4.4, 4.4, z_base=0.0, z_foot=3.6, z_peak=8.6, n_ang=22, n_rad=8),
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 21.0, 10.8, 16.5, 7.4, 11.4, z_base=-1.5, z_skirt=3.2, z_ridge=9.6, z_groove=4.6, name="fx_cbez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 10.6, z_base=3.2, z_girdle=6.8, z_apex=11.4, name="fx_cgem")
    crown = make_orthogonal_4pt_star_mm(0.0, 20.0, 7.2, 9.6, 6.4, 2.6, 2.6, z_base=-0.8, z_skirt=2.4, z_valley=5.0, z_apex=8.6)
    m = clip_flat_back_mm(union_all([mirror_x_union(vol_r), bez, gem, crown]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def c007_h04_curved_yaoqing_gauntlet_wind_crest() -> mf.Manifold:
    """Feixiao's Curved Yaoqing Forearm Gauntlet Wind-Blade Crest (`84 x 96 mm` arc, forearm-contoured!)."""
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, 48.0), (22.0, 38.0), (42.0, 10.0), (36.0, -26.0), (18.0, -44.0), (0.0, -48.0)
    ]), max_edge=2.6)
    shell = _beveled_plaque(outer, z_thick=6.8, bevel=2.0, recess_inset=5.8, z_recess=4.6, name="fx_gsh")
    # Sweeping Yaoqing twin wind-blade ribs framing a vertical jade spine
    wb_in = np.array([[8.0, -28.0], [22.0, -4.0], [32.0, 22.0]])
    wb_out = np.array([[15.0, -22.0], [30.0, 0.0], [38.0, 26.0]])
    blade_r = build_sculpted_ribbon_mm(wb_in, wb_out, prof_acanthus_blade(3.8, 3.8, 9.4, 0.45), n_s=52, n_u=20, z_base=2.0, name="fx_gwb")
    keel_L = np.array([[-1.0, 42.0], [-6.4, 6.0], [-4.8, -24.0], [-1.0, -42.0]])
    keel = build_sculpted_ribbon_mm(keel_L, mirror_x(keel_L), prof_baroque_keel(4.0, 10.6, 0.50, 0.65, 0.58), n_s=64, n_u=20, z_base=2.0, name="fx_gk")
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 6.2, 10.4, z_base=4.0, z_girdle=8.6, z_apex=12.4)
    flat = clip_flat_back_mm(union_all([shell, mirror_x_union(blade_r), keel, gem]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=46.0, r_vert=None,
        bridges=[(0.0, 22.0, 14.0, 3.0, 10.5, "x"), (0.0, -22.0, 14.0, 3.0, 10.5, "x")],
        max_edge_mm=2.0,
    )


def c007_p01_tassel_jade_belt_drop() -> mf.Manifold:
    """Feixiao's Sculpted Xianzhou Tassel-Jade Belt Drop (`24 x 54 mm`, top jump-ring eyelet)."""
    outer = _sym_poly_from_right([
        (0.0, 21.0), (9.5, 19.0), (12.0, 12.0), (10.5, -14.0), (6.0, -21.0), (0.0, -25.0)
    ])
    body = _beveled_plaque(outer, z_thick=5.4, bevel=1.35, recess_inset=3.6, z_recess=3.6, name="fx_jdrop")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 9.8, z_base=2.2, z_girdle=5.0, z_apex=6.8)
    cloud_top = make_domed_bead_mm(0.0, 16.5, 4.2, 3.0, z_base=2.0, z_foot=4.8, z_peak=6.6, n_ang=20, n_rad=6)
    eye = make_jump_ring_eyelet(0.0, 24.5, outer_r=4.2, hole_r=1.9, z_base=-0.4, z_top=3.8, bevel=0.65, n_seg=32)
    gus = _chamfered_box(5.0, 5.2, 3.8, bevel=0.6, cx=0.0, cy=21.0, z0=0.0)
    return clip_flat_back(body + gem + cloud_top + eye + gus, z_min=0.0)


# ===========================================================================
# C008 — AGLAEA (Amphoreus)
# ===========================================================================
def c008_h01_curved_greek_laurel_crown() -> mf.Manifold:
    """Aglaea's Curved Greek Gold Laurel Wreath Crown (`164 mm` arc, sunburst emblem + 3 MW_66 bridges!)."""
    return build_curved_laurel_crown(
        arc_w_mm=164.0,
        n_leaf_pairs=6,
        leaf_len_mm=28.5,
        center_emblem="sunburst",
        r_horiz=80.5,
        r_vert=135.0,
        with_rig=True,
    )


def c008_h02_curved_golden_upper_arm_cuff() -> mf.Manifold:
    """Aglaea's Curved Amphoreus Golden Upper-Arm Cuff (`86 x 41 mm` arc, bicep-contoured!)."""
    r_top_in = np.array([[-44.0, 11.5], [-22.0, 12.5], [0.0, 13.0]])
    r_top_out = np.array([[-44.0, 18.0], [-22.0, 19.5], [0.0, 20.5]])
    r_bot_in = np.array([[-44.0, -18.0], [-22.0, -19.5], [0.0, -20.5]])
    r_bot_out = np.array([[-44.0, -11.5], [-22.0, -12.5], [0.0, -13.0]])
    rail_t = build_sculpted_ribbon_mm(mirror_loop_L_to_R(r_top_in), mirror_loop_L_to_R(r_top_out), prof_concave_fluted_band(2.0, 6.8, 7.2, 4.4), n_s=110, n_u=22, z_base=-1.4, name="ag_crt")
    rail_b = build_sculpted_ribbon_mm(mirror_loop_L_to_R(r_bot_in), mirror_loop_L_to_R(r_bot_out), prof_concave_fluted_band(2.0, 6.8, 7.2, 4.4), n_s=110, n_u=22, z_base=-1.42, name="ag_crb")
    wv_in = np.array([[8.0, -12.0], [18.0, 0.0], [28.0, 12.0], [38.0, 0.0], [43.0, -12.0]])
    wv_out = np.array([[8.0, -6.0], [18.0, 6.0], [28.0, 18.0], [38.0, 6.0], [43.0, -6.0]])
    wave_r = build_sculpted_ribbon_mm(wv_in, wv_out, prof_baroque_keel(2.0, 7.4, 0.50, 0.65, 0.45), n_s=64, n_u=20, z_base=-1.4, name="ag_cwv")
    end_r = _beveled_bar_2d((42.0, -16.0), (42.0, 16.0), width=5.6, z_thick=6.6, bevel=0.8)
    leaf_u = build_laurel_leaf_blade(length_mm=20.0, width_mm=8.4, z_peak=7.2)
    leaves_r = union_all([
        leaf_u.rotate([0.0, 0.0, -72.0]).translate([10.0, 4.0, 0.0]),
        leaf_u.rotate([0.0, 0.0, -108.0]).translate([10.0, -4.0, 0.0]),
    ])
    sun = make_radial_star_mm(0.0, 0.0, 12, 18.5, 13.5, 8.8, z_base=-1.0, z_skirt=2.6, z_valley=5.6, z_apex=9.8)
    boss = make_domed_bead_mm(0.0, 0.0, 6.4, 6.4, z_base=2.0, z_foot=6.8, z_peak=10.4, n_ang=28, n_rad=9)
    flat = clip_flat_back_mm(union_all([rail_t, rail_b, mirror_x_union(wave_r + end_r + leaves_r), sun, boss]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=44.0, r_vert=None,
        bridges=[(-30.0, 0.0, 12.0, 2.8, 10.0, "y"), (30.0, 0.0, 12.0, 2.8, 10.0, "y")],
        max_edge_mm=1.8,
    )


def c008_h03_sunburst_drapery_chest_fibula() -> mf.Manifold:
    """Aglaea's Sunburst Drapery Chest Fibula (`72 x 60 mm`, flat Z=0)."""
    sun = make_radial_star_mm(0.0, 2.0, 12, 26.0, 19.0, 11.5, z_base=-1.2, z_skirt=2.8, z_valley=5.8, z_apex=10.6, phase_deg=90.0, name="ag_fsun")
    r_in, r_out = _circle_ring(10.5, 15.6, n=72, cx=0.0, cy=2.0)
    ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(2.0, 8.8, 9.2, 6.0), n_u=26, z_base=-1.2, name="ag_fring")
    beads = [
        make_domed_bead_mm(13.0 * math.cos(k * math.pi / 6.0), 2.0 + 13.0 * math.sin(k * math.pi / 6.0), 1.9, 1.9, z_base=2.0, z_foot=6.8, z_peak=9.8, n_ang=16, n_rad=6)
        for k in range(12)
    ]
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.8, 8.8, z_base=2.8, z_girdle=7.6, z_apex=11.8, name="ag_fgem")
    leaf_u = build_laurel_leaf_blade(length_mm=24.0, width_mm=9.4, z_peak=7.6)
    wings_r = union_all([
        leaf_u.rotate([0.0, 0.0, -48.0]).translate([11.0, 7.0, 0.0]),
        leaf_u.rotate([0.0, 0.0, -82.0]).translate([12.0, 0.5, 0.0]),
        leaf_u.scale([0.85, 0.85, 0.95]).rotate([0.0, 0.0, -116.0]).translate([9.5, -5.5, 0.0]),
    ])
    drop = make_faceted_diamond_gem_mm(0.0, -22.0, 5.2, 9.2, z_base=-0.6, z_girdle=4.8, z_apex=8.4)
    m = clip_flat_back_mm(union_all([sun, ring, gem, drop, mirror_x_union(wings_r)] + beads))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 2.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 2.0, 8.2)])


def c008_h04_curved_amphoreus_waist_drapery_yoke() -> mf.Manifold:
    """Aglaea's Curved Amphoreus Golden Waist Drapery Yoke (`124 x 66 mm` arc, matching C008 tile 2!)."""
    # Sweeping Amphoreus gold scroll sash plaque with central solar bezel & layered Greek laurel garlands!
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, 32.0), (26.0, 24.0), (54.0, 18.0), (62.0, 4.0), (52.0, -16.0), (24.0, -24.0), (0.0, -34.0)
    ]), max_edge=2.8)
    base = _beveled_plaque(outer, z_thick=6.4, bevel=1.8, recess_inset=5.4, z_recess=4.4, name="ag_wyb")
    # Sweeping Amphoreus Greek lower scroll + upper laurel garlands (cleanly separated, zero overlap slivers!)
    sc_in = np.array([[14.0, -18.0], [32.0, -14.0], [48.0, -6.0]])
    sc_out = np.array([[14.0, -10.5], [34.0, -6.0], [51.0, 2.0]])
    scroll_r = build_sculpted_ribbon_mm(sc_in, sc_out, prof_concave_fluted_band(3.6, 8.2, 8.6, 5.8), n_s=52, n_u=20, z_base=1.8, name="ag_wsc")
    leaf = build_laurel_leaf_blade(length_mm=22.0, width_mm=9.0, z_peak=6.6)
    garland_r = union_all([
        leaf.rotate([0.0, 0.0, -56.0]).translate([18.0, 6.5, 2.4]),
        leaf.rotate([0.0, 0.0, -78.0]).translate([34.0, 6.5, 2.4]),
    ])
    sun = make_radial_star_mm(0.0, 0.0, 12, 23.0, 17.0, 9.8, z_base=2.0, z_skirt=5.0, z_valley=7.0, z_apex=10.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 9.2, z_base=4.2, z_girdle=8.4, z_apex=12.2)
    flat = clip_flat_back_mm(union_all([base, mirror_x_union(scroll_r + garland_r), sun, gem]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=104.0, r_vert=None,
        bridges=[(-36.0, 0.0, 12.0, 2.8, 10.0, "y"), (0.0, 0.0, 12.0, 2.8, 10.5, "y"), (36.0, 0.0, 12.0, 2.8, 10.0, "y")],
        max_edge_mm=1.6,
    )


def c008_p01_greek_meander_belt_plaque() -> mf.Manifold:
    """Aglaea's Geometric Greek-Key Meander Belt Plaque (`42 x 24 mm`, flush Z=0 stitch tunnel)."""
    outer = _sym_poly_from_right([(0.0, 12.0), (19.0, 12.0), (21.0, 10.0), (21.0, -10.0), (19.0, -12.0), (0.0, -12.0)])
    base = _beveled_plaque(outer, z_thick=5.2, bevel=1.0, recess_inset=3.0, z_recess=3.6, name="ag_mbase")
    frets = [
        _chamfered_box(32.0, 2.0, 2.0, bevel=0.3, cx=0.0, cy=6.8, z0=3.4),
        _chamfered_box(32.0, 2.0, 2.0, bevel=0.3, cx=0.0, cy=-6.8, z0=3.4),
    ]
    for cx in (-11.0, 0.0, 11.0):
        frets.extend([
            _chamfered_box(7.4, 2.0, 2.0, bevel=0.3, cx=cx, cy=3.2, z0=3.4),
            _chamfered_box(7.4, 2.0, 2.0, bevel=0.3, cx=cx, cy=-3.2, z0=3.4),
            _chamfered_box(2.0, 7.6, 2.0, bevel=0.3, cx=cx - 2.7, cy=0.0, z0=3.4),
            _chamfered_box(2.0, 5.0, 2.0, bevel=0.3, cx=cx + 2.7, cy=1.3, z0=3.4),
            _chamfered_box(3.8, 2.0, 2.0, bevel=0.3, cx=cx + 0.9, cy=0.0, z0=3.4),
        ])
    m = clip_flat_back(base + union_all(frets), z_min=0.0)
    return apply_recessed_stitch_tunnel(m, cx=0.0, cy=0.0, bar_width=3.2, bar_thick=1.2, tunnel_w=2.4, tunnel_h=1.4, pocket_len=2.2, axis="x")


def _make_themed_collar_tip(style: str = "genius_star") -> mf.Manifold:
    """Character-bespoke beveled collar pinch tip (hidden rear click-in clip slot + sculpted emblem overlay)."""
    base = motif_collar_tip_spear(28.0, 36.0, with_clip_slot=True)
    if style == "genius_star":
        emb = union_all([
            make_orthogonal_4pt_star_mm(0.0, -3.5, 6.2, 8.2, 8.2, 2.2, 2.2, z_base=2.2, z_skirt=4.0, z_valley=4.8, z_apex=6.4),
            make_domed_bead_mm(0.0, 7.5, 2.1, 2.1, z_base=2.2, z_foot=4.2, z_peak=5.6, n_ang=16, n_rad=5),
        ])
    elif style == "casino_spade":
        emb = union_all([
            _beveled_plaque(_spade_poly(5.6, 6.8, cy=-3.5), z_thick=6.2, bevel=0.85, name="ctip_spade").translate([0.0, 0.0, 0.0]),
            make_faceted_diamond_gem_mm(0.0, 7.2, 2.4, 3.2, z_base=2.2, z_girdle=4.6, z_apex=6.0),
        ])
    else:  # spider_hourglass (Kafka)
        emb = union_all([
            make_faceted_diamond_gem_mm(0.0, -0.5, 3.2, 4.4, z_base=2.2, z_girdle=4.6, z_apex=6.2),
            make_faceted_diamond_gem_mm(0.0, -7.8, 3.6, 5.2, z_base=2.2, z_girdle=4.6, z_apex=6.4),
            make_domed_bead_mm(0.0, 7.6, 1.8, 1.8, z_base=2.2, z_foot=4.2, z_peak=5.5, n_ang=16, n_rad=5),
        ])
    # Re-ensure rear clip slot stays unobstructed (base already has clip slot below Z=2.2; emb starts at Z>=2.2!)
    return clip_flat_back(base + (emb - _chamfered_box(40.0, 50.0, 2.4, bevel=0.0, cx=0.0, cy=0.0, z0=-0.2)), z_min=0.0)


def c008_p02_curved_ankle_laurel_clasp() -> mf.Manifold:
    """Aglaea's Curved Sandal / Ankle Laurel Clasp (`51 x 17 mm` arc, ankle-contoured!)."""
    leaf = build_laurel_leaf_blade(length_mm=22.0, width_mm=9.2, z_peak=6.2)
    sprig_r = union_all([
        leaf.rotate([0.0, 0.0, -76.0]).translate([4.0, 1.5, 0.0]),
        leaf.scale([0.82, 0.82, 0.95]).rotate([0.0, 0.0, -104.0]).translate([4.0, -1.5, 0.0]),
    ])
    hub = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.8, z_base=0.0, z_girdle=5.2, z_apex=7.6)
    flat = clip_flat_back_mm(mirror_x_union(sprig_r) + hub)
    br = _make_clean_underside_bridge(0.0, 0.0, tun_w=9.2, tun_h=2.4, length=8.4, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br, r_horiz=36.0, r_vert=None, bridges=None, max_edge_mm=1.8)


def c008_p03_laurel_leaf_hairpin() -> mf.Manifold:
    """Aglaea's Sculpted 3-Leaf Golden Laurel Hairpin (`42 x 26 mm`, MW_66 hair-clip tunnel)."""
    leaf = build_laurel_leaf_blade(length_mm=26.0, width_mm=10.5, z_peak=6.4)
    parts = [
        leaf.rotate([0.0, 0.0, -90.0]).translate([-6.0, 0.0, 0.0]),
        leaf.scale([0.84, 0.84, 0.95]).rotate([0.0, 0.0, -58.0]).translate([-12.0, 1.0, 0.0]),
        leaf.scale([0.84, 0.84, 0.95]).rotate([0.0, 0.0, -122.0]).translate([-12.0, -1.0, 0.0]),
        make_domed_bead_mm(-13.0, 0.0, 3.6, 3.6, z_base=0.0, z_foot=3.2, z_peak=7.0, n_ang=20, n_rad=7),
    ]
    m = clip_flat_back_mm(union_all(parts))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(-2.0, 0.0))


def c008_p04_curved_golden_choker_collar() -> mf.Manifold:
    """Aglaea's Curved Golden Sunburst Choker Collar (`106 x 46 mm` arc, neck-contoured!)."""
    bL_in = np.array([[-52.0, 12.0], [-26.0, 2.0], [0.0, -4.0]])
    bL_out = np.array([[-52.0, 21.0], [-26.0, 12.0], [0.0, 7.0]])
    band = build_sculpted_ribbon_mm(mirror_loop_L_to_R(bL_in), mirror_loop_L_to_R(bL_out), prof_concave_fluted_band(2.0, 7.4, 7.8, 5.0), n_s=108, n_u=22, z_base=-1.4, name="ag_chk")
    sun = make_radial_star_mm(0.0, -1.0, 12, 21.0, 15.0, 8.4, z_base=-1.0, z_skirt=2.8, z_valley=5.6, z_apex=10.2)
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 5.6, 7.8, z_base=3.0, z_girdle=7.6, z_apex=11.4)
    flat = clip_flat_back_mm(band + sun + gem)
    br_l = _make_clean_underside_bridge(-30.0, 8.0, tun_w=9.2, tun_h=2.4, length=7.4, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(30.0, 8.0, tun_w=9.2, tun_h=2.4, length=7.4, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br_l + br_r, r_horiz=68.0, r_vert=None, bridges=None, max_edge_mm=2.0)


# ===========================================================================
# C009 — ANAXA (Amphoreus)
# ===========================================================================
def c009_h01_curved_alchemy_eyepatch(with_rig: bool = True) -> mf.Manifold:
    """
    Anaxa's Curved Ergonomic Alchemy Eye-Patch (`73 x 58 mm` arc, adult orbital mannequin fit!).
    Exact-1-genus underside bridges ensure `genus(H01 Rigged) == genus(H01B Clean) + 2`!
    """
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, 27.5), (17.0, 24.5), (32.0, 13.5), (36.0, -2.0), (29.0, -17.5), (15.0, -26.5), (0.0, -29.0)
    ]), max_edge=2.2)
    shell = _beveled_plaque(outer, z_thick=5.4, bevel=1.8, name="anx_eshell")
    r_in, r_out = _circle_ring(15.5, 20.5, n=64, cx=0.0, cy=-1.0)
    ring = build_closed_ring_ribbon_mm(r_in, r_out, prof_concave_fluted_band(2.4, 7.6, 8.0, 5.4), n_u=22, z_base=1.8, name="anx_ering")
    star = make_orthogonal_4pt_star_mm(0.0, -1.0, 18.5, 21.5, 21.5, 5.2, 5.2, z_base=2.0, z_skirt=5.2, z_valley=6.8, z_apex=9.8, name="anx_estar")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 5.4, 7.8, z_base=4.0, z_girdle=7.6, z_apex=10.8, name="anx_egem")
    rivs = mirror_x_union(union_all([
        make_domed_bead_mm(25.0, 10.0, 2.2, 2.2, z_base=2.0, z_foot=5.0, z_peak=7.2, n_ang=18, n_rad=6),
        make_domed_bead_mm(23.0, -12.0, 2.2, 2.2, z_base=2.0, z_foot=5.0, z_peak=7.2, n_ang=18, n_rad=6),
    ]))
    flat = clip_flat_back_mm(union_all([shell, ring, star, gem, rivs]))
    if with_rig:
        b_l = _make_clean_underside_bridge(-24.0, 2.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", base_embed=1.4)
        b_r = _make_clean_underside_bridge(24.0, 2.0, tun_w=10.4, tun_h=2.6, length=9.6, axis="y", base_embed=1.4)
        flat = flat + b_l + b_r
    return apply_mw99_dome_wrap(flat, r_horiz=78.5, r_vert=128.0, bridges=None, max_edge_mm=1.8)


def c009_h02_astrolabe_compass_chest_brooch() -> mf.Manifold:
    """Anaxa's Geometric Astrolabe / Compass Chest Brooch (`67 x 67 mm`, flat Z=0)."""
    r1_in, r1_out = _circle_ring(26.5, 33.5, n=96)
    ring1 = build_closed_ring_ribbon_mm(r1_in, r1_out, prof_concave_fluted_band(2.0, 7.8, 8.2, 5.2), n_u=26, z_base=-1.4, name="anx_ar1")
    r2_in, r2_out = _circle_ring(15.5, 19.5, n=72)
    ring2 = build_closed_ring_ribbon_mm(r2_in, r2_out, prof_baroque_keel(2.0, 7.6, 0.50, 0.65, 0.50), n_u=22, z_base=-1.4, name="anx_ar2")
    ecl = _beveled_bar_2d((-30.0, -14.0), (30.0, 14.0), width=4.2, z_thick=6.4, bevel=0.7)
    ecl2 = _beveled_bar_2d((-30.0, 14.0), (30.0, -14.0), width=4.2, z_thick=6.4, bevel=0.7)
    star = make_radial_star_mm(0.0, 0.0, 8, 33.0, 25.0, 11.5, z_base=-1.2, z_skirt=2.6, z_valley=5.6, z_apex=10.6, phase_deg=90.0, name="anx_ast")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 10.6, 13.8, 8.0, 10.6, 5.0, 6.8, z_base=-1.0, z_skirt=3.4, z_ridge=9.8, z_groove=5.2, name="anx_abez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.4, z_base=3.4, z_girdle=7.4, z_apex=11.6, name="anx_agem")
    pips = [
        make_domed_bead_mm(30.0 * math.cos(k * math.pi / 6.0), 30.0 * math.sin(k * math.pi / 6.0), 2.0, 2.0, z_base=2.0, z_foot=6.2, z_peak=9.0, n_ang=16, n_rad=6)
        for k in range(12)
    ]
    m = clip_flat_back_mm(union_all([ring1, ring2, ecl, ecl2, star, bez, gem] + pips))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


def c009_h03_curved_scholar_collar_torque() -> mf.Manifold:
    """Anaxa's Curved Ornate Scholar Collar Torque Clasp (`108 x 44 mm` arc, neck-contoured!)."""
    uL_in = np.array([[-54.0, 14.0], [-28.0, 4.0], [0.0, -2.0]])
    uL_out = np.array([[-54.0, 21.0], [-28.0, 11.5], [0.0, 6.0]])
    lL_in = np.array([[-48.0, -2.0], [-24.0, -12.0], [0.0, -18.0]])
    lL_out = np.array([[-48.0, 4.5], [-24.0, -5.0], [0.0, -11.0]])
    upper = build_sculpted_ribbon_mm(mirror_loop_L_to_R(uL_in), mirror_loop_L_to_R(uL_out), prof_concave_fluted_band(2.0, 7.6, 8.0, 5.0), n_s=120, n_u=24, z_base=-1.5, name="anx_tu")
    lower = build_sculpted_ribbon_mm(mirror_loop_L_to_R(lL_in), mirror_loop_L_to_R(lL_out), prof_baroque_keel(2.0, 7.4, 0.50, 0.65, 0.48), n_s=110, n_u=22, z_base=-1.53, name="anx_tl")
    truss_r = union_all([
        _beveled_bar_2d((24.0, -8.0), (24.0, 9.0), width=4.6, z_thick=6.4, bevel=0.75),
        _beveled_bar_2d((44.0, 2.0), (48.0, 16.0), width=5.0, z_thick=6.6, bevel=0.75),
        make_domed_bead_mm(24.0, 0.5, 3.4, 3.4, z_base=0.0, z_foot=3.6, z_peak=8.2, n_ang=20, n_rad=7),
        make_faceted_diamond_gem_mm(46.0, 9.0, 3.8, 5.6, z_base=1.0, z_girdle=5.2, z_apex=8.2, rot_deg=-15.0),
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, -6.0, 12.6, 17.5, 9.6, 13.6, 6.4, 9.2, z_base=-1.4, z_skirt=3.2, z_ridge=9.6, z_groove=4.8, name="anx_tbez")
    gem = make_faceted_diamond_gem_mm(0.0, -6.0, 6.0, 8.8, z_base=3.2, z_girdle=6.8, z_apex=11.4, name="anx_tgem")
    flat = clip_flat_back_mm(union_all([upper, lower, mirror_x_union(truss_r), bez, gem]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=68.0, r_vert=None,
        bridges=[(-32.0, 2.0, 10.4, 2.6, 9.4, "y"), (32.0, 2.0, 10.4, 2.6, 9.4, "y")],
        max_edge_mm=2.0,
    )


# ===========================================================================
# C010 — KAFKA (Stellaron Hunters)
# ===========================================================================
def c010_h01_curved_spiderweb_biker_sunglasses() -> mf.Manifold:
    """Kafka's Curved Spider-Web Biker Sunglasses (`139 x 37 mm` curved, `IPD=64 mm`, 100% open pierced lenses!)."""
    ipd_half = 32.0
    # Compute inward offset on the 8-vertex CCW cat-eye polygon BEFORE subdividing (zero self-intersecting corners!)
    base_out = _ccw(np.array([
        [ipd_half - 24.0, 0.5], [ipd_half - 18.0, -11.0], [ipd_half - 2.0, -16.5],
        [ipd_half + 17.5, -13.5], [ipd_half + 28.5, 5.5], [ipd_half + 24.5, 19.0],
        [ipd_half - 4.0, 14.5], [ipd_half - 22.0, 9.5],
    ], dtype=np.float64))
    base_in = _offset_inward(base_out, 5.2)
    # Paired edge-matched subdivision so outer_r[i] <-> inner_r[i] are 1-to-1 strictly nested & non-crossing!
    out_list, in_list = [], []
    n_v = len(base_out)
    for i in range(n_v):
        po0, po1 = base_out[i], base_out[(i + 1) % n_v]
        pi0, pi1 = base_in[i], base_in[(i + 1) % n_v]
        k_n = max(4, int(math.ceil(float(np.hypot(*(po1 - po0))) / 2.2)))
        for k in range(k_n):
            t = k / float(k_n)
            out_list.append(po0 * (1.0 - t) + po1 * t)
            in_list.append(pi0 * (1.0 - t) + pi1 * t)
    outer_r = np.asarray(out_list, dtype=np.float64)
    inner_r = np.asarray(in_list, dtype=np.float64)
    frame_r = build_closed_ring_ribbon_mm(inner_r, outer_r, prof_baroque_keel(2.0, 6.2, 0.50, 0.65, 0.55), n_u=20, z_base=-1.2, name="kaf_fr")
    # Temple spider-web wing stays strictly outside inner_r.max() so lens aperture stays 100% clear!
    wing_r = _chamfered_box(18.0, 13.0, 6.2, bevel=0.9, cx=66.5, cy=10.5, z0=-1.0)
    web_r = union_all([
        _beveled_bar_2d((57.0, 15.8), (74.5, 15.8), width=2.8, z_thick=7.4, bevel=0.5, z_base=-1.0),
        _beveled_bar_2d((57.5, 10.5), (74.5, 6.0), width=2.6, z_thick=7.4, bevel=0.5, z_base=-1.0),
        _beveled_bar_2d((63.5, 17.0), (63.5, 4.5), width=2.4, z_thick=7.4, bevel=0.45, z_base=-1.0),
        make_faceted_diamond_gem_mm(68.0, 11.2, 3.4, 4.8, z_base=1.8, z_girdle=5.4, z_apex=7.8),
    ])
    # Nose bridge & brow bar terminate strictly inside the 5.2 mm nasal frame rim (x=8..13.2), NEVER entering the lens!
    bridge = _chamfered_box(22.0, 5.2, 6.6, bevel=0.85, cx=0.0, cy=4.5, z0=-1.0)
    brow = _chamfered_box(30.0, 4.0, 6.4, bevel=0.75, cx=0.0, cy=11.8, z0=-1.0)
    br_r = _make_clean_underside_bridge(67.0, 10.5, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.5)
    flat = clip_flat_back_mm(union_all([mirror_x_union(frame_r + wing_r + web_r), bridge, brow]))
    wrapped = apply_mw99_dome_wrap(flat + mirror_x_union(br_r), r_horiz=79.0, r_vert=132.0, bridges=None, max_edge_mm=1.6)
    # Enforce bit-exact X=0 mirror symmetry after dome wrap (`v2v_max = 0.0000 mm`, 0/0/0/0 watertight!)
    pos_x = mf.Manifold.cube([200.0, 200.0, 200.0], center=False).translate([0.0, -100.0, -10.0])
    half = wrapped ^ pos_x
    return half + half.mirror([1.0, 0.0, 0.0])


def c010_h02_sculpted_spider_crest_brooch() -> mf.Manifold:
    """Kafka's Sculpted Geometric Spider-Crest Lapel / Coat Brooch (`60 x 73 mm`, flat Z=0)."""
    a6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hex_o = _ccw(np.column_stack([31.5 * np.cos(a6), 36.5 * np.sin(a6)]))
    hex_i = _offset_inward(hex_o, 4.6)
    web_frame = make_beveled_frame_ring(hex_o, 0.5 * (hex_o + hex_i), hex_i, z_base=0.0, z_outer_lip=2.2, z_ridge=6.6, z_inner_lip=2.2, name="kaf_whex")
    leg3_L, leg3_R = _ribbon_lr_perp([(5.2, -9.5), (19.0, -21.0), (23.0, -29.0)], [2.1, 2.2, 1.8], n_out=18)
    legs_r_defs = [
        (np.array([[3.5, 8.0], [16.0, 22.0], [21.0, 31.0]]), np.array([[6.5, 5.0], [20.5, 20.0], [25.0, 29.0]])),
        (np.array([[5.0, 4.0], [22.0, 12.0], [30.0, 14.0]]), np.array([[6.5, 0.5], [22.0, 7.5], [30.0, 9.5]])),
        (np.array([[5.0, -2.0], [22.0, -5.0], [30.0, -13.0]]), np.array([[6.5, -5.5], [20.5, -9.5], [29.0, -17.5]])),
        (leg3_L, leg3_R),
    ]
    legs_r = union_all([
        build_sculpted_ribbon_mm(l_in, l_out, prof_baroque_keel(2.0, 7.8, 0.50, 0.65, 0.58), n_s=44, n_u=18, z_base=-1.2 - 0.02 * i, min_tip_w_mm=1.6, name=f"kaf_lg{i}")
        for i, (l_in, l_out) in enumerate(legs_r_defs)
    ])
    thorax = make_beveled_diamond_bezel_mm(0.0, 10.5, 9.5, 11.5, 7.2, 8.8, 4.4, 5.4, z_base=-1.2, z_skirt=3.2, z_ridge=9.6, z_groove=5.4, name="kaf_th")
    th_gem = make_faceted_diamond_gem_mm(0.0, 10.5, 4.2, 5.2, z_base=3.4, z_girdle=7.2, z_apex=10.6, name="kaf_thg")
    abd_bez = make_beveled_diamond_bezel_mm(0.0, -11.0, 13.8, 20.5, 10.6, 16.0, 6.8, 10.6, z_base=-1.2, z_skirt=3.4, z_ridge=10.2, z_groove=5.0, name="kaf_abd")
    abd_gem = make_faceted_diamond_gem_mm(0.0, -11.0, 6.4, 10.0, z_base=3.4, z_girdle=7.4, z_apex=11.8, name="kaf_abdg")
    tie = _chamfered_box(16.0, 36.0, 5.2, bevel=0.8, cx=0.0, cy=-1.0, z0=0.0)
    m = clip_flat_back_mm(union_all([web_frame, mirror_x_union(legs_r), tie, thorax, th_gem, abd_bez, abd_gem]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, -2.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, -10.0, 8.2)])


def c010_h03_curved_thigh_boot_strap_buckle() -> mf.Manifold:
    """Kafka's Curved Thigh / Boot Harness Strap Buckle (`65 x 48 mm` arc, leg-contoured!)."""
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, 24.0), (23.0, 24.0), (31.0, 15.0), (31.0, -15.0), (23.0, -24.0), (0.0, -24.0)
    ]), max_edge=2.4)
    body = _beveled_plaque(outer, z_thick=6.8, bevel=1.5, name="kaf_tb")
    s_l = _beveled_slot_cutter(6.4, 28.0, 0.0, 6.8, flare=0.85, cx=-15.5, cy=0.0)
    s_r = _beveled_slot_cutter(6.4, 28.0, 0.0, 6.8, flare=0.85, cx=15.5, cy=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 11.5, z_base=2.2, z_girdle=6.4, z_apex=9.6, name="kaf_tbg")
    bolts = union_all([
        _hex_bolt_boss(sx * 23.0, sy * 17.5, 2.3, 4.0, 7.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    flat = clip_flat_back_mm((body - (s_l + s_r)) + gem + bolts)
    return apply_mw99_dome_wrap(flat, r_horiz=56.0, r_vert=None, bridges=None, max_edge_mm=2.0)


def c010_h04_curved_backcoat_spider_yoke() -> mf.Manifold:
    """Kafka's Curved Pierced Spider-Web Back-Coat Shoulder Yoke (`136 x 60 mm` arc, upper-back contoured!)."""
    # Pierced Stellaron spider-web filigree wing frame + crisp radial web struts + central beveled spider-diamond!
    yL_out = np.array([[-1.0, 26.0], [-26.0, 19.0], [-56.0, 26.0], [-65.0, 9.0], [-46.0, -12.0], [-18.0, -24.0], [0.0, -32.0]])
    yL_in = np.array([[-0.8, 18.0], [-20.0, 11.5], [-46.0, 18.5], [-54.0, 6.0], [-37.0, -7.0], [-14.0, -17.0], [0.0, -24.0]])
    rim = build_sculpted_ribbon_mm(mirror_loop_L_to_R(yL_in), mirror_loop_L_to_R(yL_out), prof_concave_fluted_band(2.2, 8.2, 8.6, 5.4), n_s=144, n_u=26, z_base=-1.6, name="kaf_yrim")
    # Pierced radial cobweb spokes + curved concentric web cross-strands (true openwork filigree!)
    web_r = union_all([
        _beveled_bar_2d((8.0, 6.0), (54.0, 21.0), width=5.4, z_thick=7.8, bevel=1.0, z_base=-1.2),
        _beveled_bar_2d((10.0, 0.0), (58.0, 8.0), width=5.6, z_thick=8.0, bevel=1.0, z_base=-1.22),
        _beveled_bar_2d((10.0, -8.0), (42.0, -10.0), width=5.2, z_thick=7.6, bevel=0.95, z_base=-1.24),
        _beveled_bar_2d((26.0, -14.0), (30.0, 16.0), width=4.6, z_thick=7.2, bevel=0.85, z_base=-1.26),
        _beveled_bar_2d((44.0, -6.0), (48.0, 18.0), width=4.4, z_thick=7.0, bevel=0.80, z_base=-1.28),
        _hex_bolt_boss(52.0, 14.0, 2.8, 3.8, 8.8),
        make_domed_bead_mm(28.0, 4.0, 3.2, 3.2, z_base=0.0, z_foot=5.4, z_peak=9.2, n_ang=20, n_rad=7),
    ])
    # Central solid beveled spider-hourglass escutcheon + proud crimson-style faceted keystone gem
    center_pl = _beveled_plaque(_subdiv_poly(np.array([[0.0, 24.0], [-18.0, 0.0], [0.0, -28.0], [18.0, 0.0]], dtype=np.float64), max_edge=2.4), z_thick=6.8, bevel=1.4, name="kaf_ycp")
    bez = make_beveled_diamond_bezel_mm(0.0, -2.0, 14.5, 22.0, 11.0, 17.0, 7.0, 11.2, z_base=1.8, z_skirt=4.8, z_ridge=10.6, z_groove=6.0)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 6.6, 10.6, z_base=4.2, z_girdle=8.4, z_apex=12.8)
    flat = clip_flat_back_mm(union_all([rim, center_pl, mirror_x_union(web_r), bez, gem]))
    # Compact underside bridges tucked strictly behind central escutcheon & outer solid rim junctions!
    br_c = _make_clean_underside_bridge(0.0, -2.0, tun_w=10.4, tun_h=2.8, length=10.0, axis="y", base_embed=1.4)
    br_l = _make_clean_underside_bridge(-52.0, 12.0, tun_w=9.2, tun_h=2.6, length=8.0, axis="y", base_embed=1.4)
    br_r = _make_clean_underside_bridge(52.0, 12.0, tun_w=9.2, tun_h=2.6, length=8.0, axis="y", base_embed=1.4)
    return apply_mw99_dome_wrap(flat + br_c + br_l + br_r, r_horiz=118.0, r_vert=None, bridges=None, max_edge_mm=1.8)


def c010_p01_jacket_chain_clasp() -> mf.Manifold:
    """Kafka's Stellaron Hunter Jacket Chain Clasp (`26 x 43 mm`, jump-ring eyelet + stitch tunnel)."""
    outer = _sym_poly_from_right([(0.0, 15.0), (11.5, 11.0), (13.0, -2.0), (8.5, -14.0), (0.0, -20.0)])
    base = _beveled_plaque(outer, z_thick=5.4, bevel=1.2, recess_inset=3.4, z_recess=3.6, name="kaf_jcl")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 4.8, 9.0, z_base=2.2, z_girdle=5.2, z_apex=7.2)
    eye = make_jump_ring_eyelet(0.0, 18.5, outer_r=4.6, hole_r=2.1, z_base=-0.4, z_top=4.2, bevel=0.7, n_seg=32)
    gus = _chamfered_box(5.6, 5.5, 4.2, bevel=0.6, cx=0.0, cy=14.8, z0=0.0)
    m = clip_flat_back(base + gem + eye + gus, z_min=0.0)
    return apply_recessed_stitch_tunnel(m, cx=0.0, cy=-2.0, bar_width=2.8, bar_thick=1.2, tunnel_w=2.2, tunnel_h=1.35, pocket_len=2.0, axis="x")


# ===========================================================================
# C011 — ACHERON (Galaxy Ranger)
# ===========================================================================
def c011_h01_curved_oni_knot_shoulder_clasp() -> mf.Manifold:
    """Acheron's Curved Oni-Knot Geometric Shoulder Clasp (`88 x 76 mm` arc, 2-axis shoulder curve!)."""
    h_in, h_out = _ribbon_lr_perp([(6.0, 17.0), (23.0, 25.5), (40.0, 32.5), (46.0, 37.0)], [4.8, 5.2, 4.4, 2.0], n_out=22)
    t_in, t_out = _ribbon_lr_perp([(10.0, -9.0), (30.0, -15.0), (43.0, -27.0), (36.0, -35.5)], [4.8, 5.0, 4.2, 2.2], n_out=22)
    k_o = _subdiv_poly(np.array([[0.0, 25.0], [-29.0, 0.0], [0.0, -29.0], [29.0, 0.0]], dtype=np.float64), max_edge=2.4)
    knot_pl = _beveled_plaque(k_o, z_thick=8.2, bevel=2.2, recess_inset=6.8, z_recess=5.4, name="ach_okpl").translate([0.0, 0.0, -0.8])
    bez = make_beveled_diamond_bezel_mm(0.0, -1.0, 12.5, 16.5, 9.6, 12.8, 6.2, 8.4, z_base=-1.2, z_skirt=4.4, z_ridge=9.8, z_groove=5.6, name="ach_obez")
    gem = make_faceted_diamond_gem_mm(0.0, -1.0, 5.8, 8.0, z_base=3.4, z_girdle=7.6, z_apex=11.8, name="ach_ogem")
    side_r = union_all([
        build_sculpted_ribbon_mm(h_in, h_out, prof_acanthus_blade(2.05, 2.05, 9.0, 0.44), n_s=64, n_u=24, z_base=-1.5, min_tip_w_mm=1.2, name="ach_oh"),
        build_sculpted_ribbon_mm(t_in, t_out, prof_acanthus_blade(1.95, 1.95, 8.4, 0.46), n_s=64, n_u=22, z_base=-1.55, min_tip_w_mm=1.2, name="ach_ot"),
        _beveled_bar_2d((16.0, -12.0), (24.0, 18.0), width=5.6, z_thick=8.0, bevel=0.8, z_base=-1.48),
        make_domed_bead_mm(22.0, 2.0, 3.4, 3.4, z_base=-1.3, z_foot=3.8, z_peak=8.4, n_ang=20, n_rad=7),
    ])
    flat = clip_flat_back_mm(union_all([knot_pl, bez, gem, mirror_x_union(side_r)]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=62.0, r_vert=130.0,
        bridges=[(-14.0, -1.0, 10.4, 2.6, 10.0, "y"), (14.0, -1.0, 10.4, 2.6, 10.0, "y")],
        max_edge_mm=2.0,
    )


def c011_h02_curved_petal_blade_hair_ornament() -> mf.Manifold:
    """Acheron's Curved Stylized 5-Blade Higanbana Petal Hair Ornament (`98 x 53 mm` arc, head-curved!)."""
    cL = np.array([[-1.0, 28.0], [-7.8, 12.0], [-6.2, -8.0], [-1.0, -22.0]])
    center = build_sculpted_ribbon_mm(cL, mirror_x(cL), prof_baroque_keel(2.0, 9.2, 0.50, 0.65, 0.60), n_s=68, n_u=24, z_base=-1.4, min_tip_w_mm=1.1, name="ach_pc")
    p1_in = np.array([[4.0, -2.0], [22.0, 6.0], [38.0, 16.0], [48.0, 24.0]])
    p1_out = np.array([[4.0, 8.0], [24.0, 18.0], [40.0, 24.0], [49.0, 26.0]])
    p2_in = np.array([[6.0, -12.0], [24.0, -10.0], [40.0, -2.0], [46.0, 4.0]])
    p2_out = np.array([[6.0, -4.0], [24.0, -1.0], [40.0, 5.0], [47.0, 6.5]])
    petals_r = union_all([
        build_sculpted_ribbon_mm(p1_in, p1_out, prof_acanthus_blade(1.8, 1.8, 8.4, 0.44), n_s=68, n_u=22, z_base=-1.42, min_tip_w_mm=1.1, name="ach_pp1"),
        build_sculpted_ribbon_mm(p2_in, p2_out, prof_acanthus_blade(1.8, 1.8, 7.6, 0.46), n_s=60, n_u=20, z_base=-1.45, min_tip_w_mm=1.1, name="ach_pp2"),
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, -2.0, 11.4, 15.0, 8.6, 11.4, 5.6, 7.6, z_base=-1.2, z_skirt=3.2, z_ridge=9.6, z_groove=5.0, name="ach_hpbez")
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 5.2, 7.2, z_base=3.2, z_girdle=7.2, z_apex=11.4, name="ach_hpgem")
    flat = clip_flat_back_mm(union_all([center, mirror_x_union(petals_r), bez, gem]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=82.0, r_vert=135.0,
        bridges=[(-24.0, 4.0, 10.4, 2.6, 9.2, "y"), (24.0, 4.0, 10.4, 2.6, 9.2, "y")],
        max_edge_mm=2.0,
    )


def c011_h03_curved_hip_leather_belt_buckle() -> mf.Manifold:
    """Acheron's Curved Hip-Contoured Leather-Strap Belt Buckle (`90 x 54 mm` arc, hip-curved!)."""
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, 27.0), (34.0, 25.0), (44.0, 14.0), (42.0, -14.0), (32.0, -25.0), (0.0, -27.0)
    ]), max_edge=2.6)
    body = _beveled_plaque(outer, z_thick=7.4, bevel=1.8, name="ach_bb")
    s_l = _beveled_slot_cutter(7.2, 31.0, 0.0, 7.4, flare=0.9, cx=-24.0, cy=0.0)
    s_r = _beveled_slot_cutter(7.2, 31.0, 0.0, 7.4, flare=0.9, cx=24.0, cy=0.0)
    bay = _chamfered_box(34.0, 32.0, 2.6, bevel=0.6, cx=0.0, cy=0.0, z0=5.6)
    slash_bar = mirror_x_union(_beveled_bar_2d((-13.0, -14.0), (13.0, 14.0), width=5.6, z_thick=8.8, bevel=1.0))
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 10.6, z_base=3.0, z_girdle=7.8, z_apex=11.0, name="ach_bbg")
    bolts = union_all([
        _hex_bolt_boss(sx * 34.0, sy * 18.0, 2.5, 4.2, 8.2)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    flat = clip_flat_back_mm((body - (s_l + s_r + bay)) + slash_bar + gem + bolts)
    return apply_mw99_dome_wrap(flat, r_horiz=115.0, r_vert=None, bridges=None, max_edge_mm=1.6)


def c011_h04_curved_forearm_nihility_bracer() -> mf.Manifold:
    """Acheron's Curved Forearm Nihility Bracer Guard (`84 x 96 mm` arc, forearm-contoured!)."""
    outer = _subdiv_poly(_sym_poly_from_right([
        (0.0, 48.0), (26.0, 36.0), (42.0, 4.0), (34.0, -32.0), (16.0, -46.0), (0.0, -48.0)
    ]), max_edge=2.0)
    shell = _beveled_plaque(outer, z_thick=6.8, bevel=2.0, recess_inset=6.0, z_recess=4.6, name="ach_bsh")
    # Crossed katana-slash Nihility armor ribs & raised Oni diamond crest (exact X=0 symmetry)!
    slashes = mirror_x_union(_beveled_bar_2d((-24.0, -23.0), (24.0, 23.0), width=5.8, z_thick=8.8, bevel=1.0))
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.6, 18.0, 9.6, 14.0, 6.2, 9.2, z_base=2.4, z_skirt=5.4, z_ridge=10.6, z_groove=6.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 8.6, z_base=4.6, z_girdle=8.6, z_apex=12.6)
    bolts = union_all([
        _hex_bolt_boss(sx * 24.0, sy * 28.0, 2.5, 3.8, 7.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])
    flat = clip_flat_back_mm(union_all([shell, slashes, bez, gem, bolts]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=46.0, r_vert=None,
        bridges=[(0.0, 22.0, 14.0, 3.0, 10.5, "x"), (0.0, -22.0, 14.0, 3.0, 10.5, "x")],
        max_edge_mm=1.6,
    )


def c011_p01_thigh_strap_keeper() -> mf.Manifold:
    """Acheron's Chamfered Thigh-Strap Keeper Loop (`38 x 18 x 8.4 mm`, 25 mm strap slot)."""
    outer = _chamfered_box(38.0, 18.0, 7.6, bevel=1.2, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(26.5, 5.4, 0.0, 7.6, flare=0.75, cx=0.0, cy=0.0)
    riv = mirror_x_union(make_domed_bead_mm(15.6, 0.0, 1.8, 1.8, z_base=3.0, z_foot=7.0, z_peak=8.4, n_ang=16, n_rad=5))
    return clip_flat_back((outer - slot) + riv, z_min=0.0)


def c011_p04_crimson_blossom_collar_brooch() -> mf.Manifold:
    """Acheron's Sculpted 5-Petal Higanbana Collar Brooch (`62 x 62 mm`, flat Z=0)."""
    a = np.linspace(0.0, 2.0 * math.pi, 70, endpoint=False)
    rad = 30.5 * (0.46 + 0.54 * np.power(np.abs(np.cos(2.5 * (a - 0.5 * math.pi))), 0.72))
    fl_poly = _ccw(np.column_stack([rad * np.cos(a), rad * np.sin(a)]))
    base = _beveled_plaque(fl_poly, z_thick=7.4, bevel=1.8, name="ach_cfl")
    star = make_radial_star_mm(0.0, 0.0, 5, 25.0, 25.0, 9.5, z_base=2.2, z_skirt=5.0, z_valley=6.8, z_apex=10.6, phase_deg=90.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.4, 8.4, z_base=4.0, z_girdle=8.0, z_apex=11.6)
    m = clip_flat_back_mm(base + star + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)])


# ===========================================================================
# C012 — FIREFLY (Stellaron Hunters / Glamoth)
# ===========================================================================
def c012_h01_curved_twin_wing_headband_crest() -> mf.Manifold:
    """Firefly's Curved Twin-Wing Ribbon Headband Crest (`129 x 47 mm` arc, head-curved + 3 MW_66 bridges!)."""
    w1_in = np.array([[6.0, -4.0], [26.0, 0.0], [48.0, 10.0], [66.0, 22.0]])
    w1_out = np.array([[6.0, 8.0], [28.0, 14.0], [52.0, 22.0], [68.0, 26.0]])
    w2_in = np.array([[8.0, -14.0], [26.0, -16.0], [44.0, -10.0], [54.0, -2.0]])
    w2_out = np.array([[8.0, -5.0], [28.0, -6.0], [46.0, -1.0], [56.0, 3.0]])
    wing_r = union_all([
        build_sculpted_ribbon_mm(w1_in, w1_out, prof_acanthus_blade(2.0, 2.0, 8.6, 0.44), n_s=76, n_u=26, z_base=-1.5, min_tip_w_mm=1.2, name="ff_w1"),
        build_sculpted_ribbon_mm(w2_in, w2_out, prof_acanthus_blade(1.8, 1.8, 7.6, 0.46), n_s=64, n_u=22, z_base=-1.53, min_tip_w_mm=1.2, name="ff_w2"),
        make_faceted_diamond_gem_mm(36.0, 6.0, 4.4, 7.2, z_base=1.8, z_girdle=6.4, z_apex=9.4, rot_deg=-62.0),
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 19.5, 11.2, 15.2, 7.6, 10.6, z_base=-1.5, z_skirt=3.2, z_ridge=9.8, z_groove=4.8, name="ff_hbez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.0, 9.8, z_base=3.4, z_girdle=7.2, z_apex=11.6, name="ff_hgem")
    crown = make_orthogonal_4pt_star_mm(0.0, 18.0, 7.0, 9.5, 6.5, 2.6, 2.6, z_base=-1.0, z_skirt=2.4, z_valley=5.0, z_apex=8.8)
    flat = clip_flat_back_mm(union_all([mirror_x_union(wing_r), bez, gem, crown]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=82.0, r_vert=135.0,
        bridges=[(-36.0, 2.0, 10.4, 2.6, 9.6, "y"), (0.0, 0.0, 10.4, 2.6, 11.0, "y"), (36.0, 2.0, 10.4, 2.6, 9.6, "y")],
        max_edge_mm=2.0,
    )


def c012_h02_sam_heraldic_chest_brooch() -> mf.Manifold:
    """Firefly's SAM Geometric Heraldic Chest Brooch (`67 x 57 mm`, flat Z=0)."""
    shield = _subdiv_poly(_sym_poly_from_right([
        (0.0, 28.0), (16.0, 21.0), (22.0, 4.0), (16.0, -16.0), (0.0, -29.0)
    ]), max_edge=2.4)
    core = _beveled_plaque(shield, z_thick=7.6, bevel=1.8, recess_inset=4.6, z_recess=5.0, name="ff_sc")
    mw_in = np.array([[15.0, -6.0], [27.0, 4.0], [32.0, 19.0]])
    mw_out = np.array([[15.0, 5.0], [29.0, 15.0], [33.5, 25.0]])
    mw2_in = np.array([[14.0, -16.0], [25.0, -10.0], [30.0, 0.0]])
    mw2_out = np.array([[14.0, -8.0], [26.0, -2.0], [31.5, 5.0]])
    wings_r = union_all([
        build_sculpted_ribbon_mm(mw_in, mw_out, prof_baroque_keel(2.0, 8.6, 0.50, 0.65, 0.62), n_s=52, n_u=22, z_base=-1.4, min_tip_w_mm=1.2, name="ff_mw1"),
        build_sculpted_ribbon_mm(mw2_in, mw2_out, prof_baroque_keel(2.0, 7.6, 0.50, 0.65, 0.58), n_s=44, n_u=20, z_base=-1.43, min_tip_w_mm=1.2, name="ff_mw2"),
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.4, 17.5, 8.8, 13.6, 5.8, 9.2, z_base=2.0, z_skirt=4.8, z_ridge=9.8, z_groove=5.6, name="ff_sbez")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 8.6, z_base=4.0, z_girdle=7.6, z_apex=11.6, name="ff_sgem")
    m = clip_flat_back_mm(union_all([core, mirror_x_union(wings_r), bez, gem]))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=26.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)])


def c012_h03_curved_coat_lapel_frog_clasp() -> mf.Manifold:
    """Firefly's Curved Coat Lapel Frog-Clasp (`58 x 26 mm` arc, chest-contoured!)."""
    s_in = np.array([[-26.0, -4.0], [-8.0, -8.0], [10.0, -5.0], [26.0, 4.0]])
    s_out = np.array([[-28.0, 4.0], [-8.0, 2.0], [12.0, 7.0], [28.0, 12.0]])
    scroll = build_sculpted_ribbon_mm(s_in, s_out, prof_concave_fluted_band(2.0, 7.4, 7.8, 4.8), n_s=72, n_u=24, z_base=-1.4, min_tip_w_mm=1.3, name="ff_lf")
    curl_in = np.array([[-16.0, -10.0], [-2.0, -14.0], [10.0, -11.0]])
    curl_out = np.array([[-18.0, -4.0], [-2.0, -7.0], [12.0, -5.0]])
    curl = build_sculpted_ribbon_mm(curl_in, curl_out, prof_baroque_keel(1.8, 6.8, 0.50, 0.65, 0.50), n_s=48, n_u=20, z_base=-1.43, name="ff_lfc")
    bez = make_beveled_diamond_bezel_mm(-16.0, -1.0, 9.6, 12.2, 7.2, 9.2, 4.6, 6.0, z_base=-1.2, z_skirt=2.8, z_ridge=8.6, z_groove=4.6, rot_deg=12.0, name="ff_lbez")
    gem = make_faceted_diamond_gem_mm(-16.0, -1.0, 4.4, 5.8, z_base=3.0, z_girdle=6.4, z_apex=9.8, rot_deg=12.0, name="ff_lgem")
    tip_bead = make_domed_bead_mm(25.0, 8.0, 3.0, 3.0, z_base=0.0, z_foot=3.2, z_peak=7.4, n_ang=20, n_rad=7)
    flat = clip_flat_back_mm(union_all([scroll, curl, bez, gem, tip_bead]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=110.0, r_vert=None,
        bridges=[(-16.0, -1.0, 8.8, 2.4, 8.6, "y"), (12.0, 1.0, 8.8, 2.4, 8.6, "y")],
        max_edge_mm=1.8,
    )


def c012_h04_curved_backcape_glamoth_clasp() -> mf.Manifold:
    """Firefly's Curved Back-Cape Glamoth Ribbon-Wing Clasp (`116 x 64 mm` arc, matching C012 tile 2!)."""
    # Sweeping Glamoth back-cape wing-shield with double emerald-tail ribbons!
    shield = _subdiv_poly(_sym_poly_from_right([
        (0.0, 28.0), (22.0, 20.0), (26.0, -4.0), (14.0, -24.0), (0.0, -32.0)
    ]), max_edge=2.6)
    core = _beveled_plaque(shield, z_thick=7.4, bevel=1.8, recess_inset=5.0, z_recess=5.0, name="ff_bsh")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.4, 17.5, 8.6, 13.6, 5.6, 9.0, z_base=2.2, z_skirt=5.0, z_ridge=10.2, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 8.4, z_base=4.0, z_girdle=8.0, z_apex=12.0)
    w_in = np.array([[18.0, -4.0], [38.0, 4.0], [56.0, 16.0]])
    w_out = np.array([[18.0, 10.0], [40.0, 18.0], [58.0, 26.0]])
    tl_in = np.array([[14.0, -16.0], [32.0, -26.0], [46.0, -24.0]])
    tl_out = np.array([[14.0, -7.0], [34.0, -16.0], [48.0, -15.0]])
    wing_r = union_all([
        build_sculpted_ribbon_mm(w_in, w_out, prof_acanthus_blade(2.0, 2.0, 8.4, 0.45), n_s=54, n_u=22, z_base=-1.4, name="ff_bcw1"),
        build_sculpted_ribbon_mm(tl_in, tl_out, prof_baroque_keel(1.8, 7.6, 0.50, 0.65, 0.48), n_s=48, n_u=20, z_base=-1.45, name="ff_bcw2"),
    ])
    flat = clip_flat_back_mm(union_all([core, bez, gem, mirror_x_union(wing_r)]))
    return apply_mw99_dome_wrap(
        flat, r_horiz=114.0, r_vert=None,
        bridges=[(-30.0, 2.0, 10.4, 2.6, 9.6, "y"), (0.0, -2.0, 10.4, 2.6, 10.2, "y"), (30.0, 2.0, 10.4, 2.6, 9.6, "y")],
        max_edge_mm=2.0,
    )


# ===========================================================================
# COMPLETE CHARACTER SPECIFICATIONS (`C001` – `C012`)
# ===========================================================================
CHARACTER_SPECS: list[dict[str, Any]] = [
    {
        "code": "C001",
        "slug": "Castorice",
        "name": "Castorice (Amphoreus)",
        "palette": ["#C9B8E8", "#6B4C8A"],
        "notes": (
            "Complete canonical Amphoreus outfit hardware kit for **Castorice**: butterfly death-flower filigree chest brooch, "
            "waist-contoured Amphoreus corset scroll plaque, head-curved butterfly-wing hairpins, curved back-waist death-blossom bustle clasp, "
            "curved lace wrist cuff clasps, thigh-garter butterfly buckles, waist chain links, ribbon finials, and flower-diamond studs. "
            "Skeletal death-dragon wings are cleanly flagged for manual organic sculpting (Zero Tripo 3D)."
        ),
        "flagged": [
            {
                "name": "Skeletal Death-Dragon Wings",
                "print_qty": 2,
                "ref_file": "07_castorice_official_splash_art.jpg",
                "crop_frac": [0.02, 0.05, 0.62, 0.63],
                "reason": "Genuinely complex articulated organic skeletal dragon-wing anatomy; excluded from parametric CAD for museum-grade quality (Zero Tripo 3D).",
            }
        ],
        "parts": [
            {"id": "H01", "slug": "Butterfly_DeathFlower_Chest_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Bodice Center", "mount": "Recessed 26 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c001_h01_butterfly_deathflower_brooch},
            {"id": "H02", "slug": "Curved_Amphoreus_Corset_Scroll_Plaque", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Front Corset / Waist", "mount": "3 hidden underside MW_66 clip/stitch bridges", "plate_group": "main", "builder": c001_h02_curved_amphoreus_corset_plaque},
            {"id": "H03", "slug": "Curved_Butterfly_Wing_Hairpin", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Hair / Side Crown (L/R)", "mount": "Hidden underside MW_66 hair-clip bridge tucked behind solid bezel", "plate_group": "main", "builder": c001_h03_curved_butterfly_hairpin},
            {"id": "H04", "slug": "Curved_BackWaist_DeathBlossom_Bustle", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Back Waist / Bustle Bow", "mount": "2 hidden underside MW_66 clip/brooch bridges + 4 closed eyelets", "plate_group": "main", "builder": c001_h04_curved_back_deathblossom_bustle},
            {"id": "P01", "slug": "Diamond_Waist_Chain_Link", "qty": 8, "zone": "Waist / Skirt Chain", "mount": "Interlocking beveled diamond chain ring", "plate_group": "accent", "builder": lambda: _make_chain_link_beveled(32.0, 18.0, 3.8, 4.8, shape="diamond")},
            {"id": "P02", "slug": "Butterfly_Ribbon_Finial_Drop", "qty": 4, "zone": "Waist & Sleeve Ribbons", "mount": "Top reinforced jump-ring eyelet (bail only)", "plate_group": "accent", "builder": lambda: motif_pendant_drop(20.0, 44.0, style="spear", z_top=5.2)},
            {"id": "P03", "slug": "DeathFlower_Collar_Stud", "qty": 6, "zone": "Collar & Bodice Trim", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(18.0, 4.8, style="flower4", mount="stitch")},
            {"id": "P04", "slug": "Curved_Lace_Wrist_Cuff_Clasp", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists / Lace Sleeves (L/R)", "mount": "2 hidden underside 10.4 mm elastic strap bridges", "plate_group": "main", "builder": lambda: _make_curved_cuff_clasp(64.0, 34.0, r_horiz=38.0, z_thick=5.8, style="fluted")},
            {"id": "P05", "slug": "ThighGarter_Butterfly_Buckle", "qty": 2, "zone": "Thigh / Leg Garter Straps (L/R)", "mount": "Twin beveled 24 mm garter webbing strap slots", "plate_group": "accent", "builder": lambda: _make_buckle_frame(54.0, 38.0, 6.0, webbing_w=24.0, style="butterfly")},
        ],
    },
    {
        "code": "C002",
        "slug": "The_Herta",
        "name": "The Herta (Genius Society)",
        "palette": ["#D6B25E", "#5B3E8C"],
        "notes": (
            "Complete canonical Genius Society SP witch outfit hardware kit for **The Herta**: curved baroque keyhole witch-hat crest, "
            "oversized ornate key-head bodice chest brooch, faceted mirror-frame diamond pendant, curved baroque rosette cape bow clasp, "
            "baroque cuff buttons, 4-point star cape studs, ribbon finials, curved boot strap buckles, and collar pinch tips + clips."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_Keyhole_WitchHat_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Witch Hat Front Crown", "mount": "3 hidden underside MW_66 hat-clip bridges + 6 closed eyelets", "plate_group": "main", "builder": c002_h01_curved_keyhole_witch_hat_crest},
            {"id": "H02", "slug": "Ornate_KeyHead_Chest_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Corset Keyhole Center", "mount": "Recessed 28 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c002_h02_ornate_keyhead_chest_brooch},
            {"id": "H03", "slug": "MirrorFrame_Diamond_Pendant", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist / Cloak Mirror Pendant", "mount": "Top jump-ring bail + flush Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c002_h03_mirror_frame_diamond_pendant},
            {"id": "H04", "slug": "Curved_Baroque_CapeBow_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Back Cape / Hat Ribbon Bow", "mount": "2 hidden underside MW_66 clip/brooch bridges + 4 closed eyelets", "plate_group": "main", "builder": c002_h04_curved_baroque_cape_bow_clasp},
            {"id": "P01", "slug": "Baroque_Keyhole_Cuff_Button", "qty": 6, "zone": "Sleeve Cuffs & Bodice", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(22.0, 5.2, style="round_bezel", mount="stitch")},
            {"id": "P02", "slug": "Genius_Star_Cape_Stud", "qty": 6, "zone": "Cape & Skirt Trim", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(22.0, 5.0, style="star4", mount="stitch")},
            {"id": "P03", "slug": "Baroque_Ribbon_Finial_Drop", "qty": 4, "zone": "Hat & Cape Ribbon Ends", "mount": "Top reinforced jump-ring eyelet (bail only)", "plate_group": "accent", "builder": lambda: motif_pendant_drop(20.0, 46.0, style="diamond", z_top=5.2)},
            {"id": "P04", "slug": "Curved_Baroque_Boot_Buckle", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boots / Ankle Straps (L/R)", "mount": "Twin beveled 24 mm contoured strap pass-through slots", "plate_group": "main", "builder": lambda: _make_curved_buckle_frame(60.0, 40.0, r_horiz=44.0, z_thick=6.0, webbing_w=24.0, center_motif="star")},
            {"id": "P05", "slug": "Genius_Collar_Pinch_Tip", "qty": 2, "zone": "Collar / Choker Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main", "builder": lambda: _make_themed_collar_tip("genius_star")},
            {"id": "P06", "slug": "ClickIn_Collar_Pinch_Clip", "qty": 2, "shared_utility": True, "infill_override": "100%", "zone": "Collar Tip Hardware (Flat-Print)", "mount": "Support-free click-in collar spring U-clip", "plate_group": "accent", "builder": build_click_in_collar_pinch_clip},
        ],
    },
    {
        "code": "C003",
        "slug": "Phainon",
        "name": "Phainon (Amphoreus)",
        "palette": ["#DFB858", "#243456"],
        "notes": (
            "Complete canonical Amphoreus hero coat armor & hardware kit for **Phainon**: 2-axis shoulder-contoured sun-burst pauldrons, "
            "laurel-sun chest cape clasp, limb-contoured greave/bracer crest plates, curved back-cape solar medallion clasp, "
            "curved solar gauntlet cuffs, weighted cape-hem medallions, geometric sword-belt buckles, solar tunic studs, and cord aglets."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_SunBurst_Shoulder_Pauldron", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders (L/R)", "mount": "2 hidden underside 14 mm strap bridges + 4 closed eyelets", "plate_group": "main", "builder": c003_h01_curved_sunburst_shoulder_pauldron},
            {"id": "H02", "slug": "LaurelSun_Chest_Cape_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Upper Chest / Cape Collar", "mount": "Recessed 30 mm brooch pin bay + twin Ø6.2 mm rear magnet pockets", "plate_group": "main", "builder": c003_h02_laurel_sun_chest_cape_clasp},
            {"id": "H03", "slug": "Curved_Greave_Bracer_Crest_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm Bracers / Greaves (L/R)", "mount": "2 hidden underside 14 mm strap bridges + 4 closed eyelets", "plate_group": "main", "builder": c003_h03_curved_greave_bracer_crest},
            {"id": "H04", "slug": "Curved_BackCape_Solar_Medallion", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Upper Back Cape Anchor", "mount": "2 hidden underside 14 mm strap/clip bridges + 4 closed eyelets", "plate_group": "main", "builder": c003_h04_curved_back_solar_cape_medallion},
            {"id": "P01", "slug": "Geometric_SwordBelt_Buckle", "qty": 2, "zone": "Waist Sword-Belt", "mount": "Twin beveled 26 mm webbing strap slots", "plate_group": "accent", "builder": lambda: _make_buckle_frame(56.0, 40.0, 6.4, webbing_w=26.0, style="oct_armor")},
            {"id": "P02", "slug": "Solar_Tunic_Placket_Stud", "qty": 8, "zone": "Coat Placket & Collar", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(20.0, 5.2, style="solar_spear", mount="stitch")},
            {"id": "P03", "slug": "Fluted_Gold_Cord_Aglet", "qty": 4, "zone": "Cape & Waist Cord Ends", "mount": "Internal knot-retention chamber (aglet)", "plate_group": "accent", "builder": lambda: motif_cord_aglet(11.0, 24.0)},
            {"id": "P04", "slug": "Curved_Gauntlet_Solar_Cuff_Clasp", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists / Gauntlet Cuffs (L/R)", "mount": "2 hidden underside 10.4 mm elastic strap bridges", "plate_group": "main", "builder": lambda: _make_curved_cuff_clasp(68.0, 38.0, r_horiz=38.0, z_thick=6.2, style="solar")},
            {"id": "P05", "slug": "CapeHem_Solar_Shield_Medallion", "qty": 2, "zone": "Cape Hem Weights (L/R)", "mount": "Flush Ø8.2 mm rear magnet pocket + Z=0 stitch tunnel", "plate_group": "accent", "builder": lambda: _make_hem_or_sash_medallion(56.0, 6.4, style="hex_shield", mount="magnet_stitch")},
        ],
    },
    {
        "code": "C004",
        "slug": "Aventurine",
        "name": "Aventurine (Ten Stonehearts — Penacony)",
        "palette": ["#E0B85A", "#1F7A70"],
        "notes": (
            "Complete canonical Ten Stonehearts casino coat hardware kit for **Aventurine**: adult mannequin-contoured `IPD=64 mm` spade-frame sunglasses, "
            "Penacony roulette & Ace-of-Spades chest brooch, wrist-contoured double-layered poker-suit cufflink clasps, Stoneheart bargaining-chip waist medallion, "
            "spade coat studs, curved boot spade buckles, clover-suit lapel brooches, collar pinch tips + flat-printed U-clips, and waistcoat chain links."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_SpadeFrame_Sunglasses_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Face / Eyes (IPD=64 mm)", "mount": "Twin underside 12 mm temple elastic/arm bridges", "plate_group": "main", "builder": c004_h01_curved_spade_sunglasses},
            {"id": "H02", "slug": "Penacony_Roulette_Spade_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Coat Lapel", "mount": "Recessed 28 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c004_h02_roulette_spade_chest_brooch},
            {"id": "H03", "slug": "Curved_PokerSuit_Cufflink_Clasp", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists / Sleeve Cuffs (L/R)", "mount": "2 hidden underside 10.4 mm elastic strap bridges + 4 eyelets", "plate_group": "main", "builder": c004_h03_curved_poker_suit_cufflink_clasp},
            {"id": "H04", "slug": "Stoneheart_CasinoChip_Waist_Medallion", "qty": 1, "hero": True, "symmetric": True, "zone": "Waist Sash / Hip Medallion", "mount": "Recessed 30 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c004_h04_stoneheart_casino_chip_medallion},
            {"id": "P01", "slug": "Casino_Spade_Coat_Stud", "qty": 8, "zone": "Coat Front & Pocket Trim", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(20.0, 5.0, style="spade", mount="stitch")},
            {"id": "P02", "slug": "Beveled_Collar_Pinch_Tip", "qty": 2, "zone": "Shirt / Coat Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main", "builder": lambda: _make_themed_collar_tip("casino_spade")},
            {"id": "P03", "slug": "ClickIn_Collar_Pinch_Clip", "qty": 2, "shared_utility": True, "infill_override": "100%", "zone": "Collar Tip Hardware (Flat-Print)", "mount": "Support-free click-in collar spring U-clip", "plate_group": "accent", "builder": build_click_in_collar_pinch_clip},
            {"id": "P04", "slug": "Waistcoat_Roulette_Chain_Link", "qty": 8, "zone": "Waistcoat / Hip Chain", "mount": "Interlocking octagonal beveled chain ring", "plate_group": "accent", "builder": lambda: _make_chain_link_beveled(36.0, 18.0, 4.0, 5.2, shape="oct")},
            {"id": "P05", "slug": "Curved_Boot_Spade_Buckle", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot / Ankle Straps (L/R)", "mount": "Twin beveled 26 mm contoured strap pass-through slots", "plate_group": "main", "builder": lambda: _make_curved_buckle_frame(74.0, 48.0, r_horiz=48.0, z_thick=6.6, webbing_w=26.0, center_motif="spade")},
            {"id": "P06", "slug": "Casino_CloverSuit_Lapel_Medallion", "qty": 2, "zone": "Coat Tail & Lapel Rosettes (L/R)", "mount": "Recessed brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "accent", "builder": lambda: _make_hem_or_sash_medallion(68.0, 6.6, style="clover_casino", mount="brooch_magnet")},
        ],
    },
    {
        "code": "C005",
        "slug": "Sunday",
        "name": "Sunday (Penacony — Harmony)",
        "palette": ["#E4C368", "#2B4170"],
        "notes": (
            "Complete canonical Penacony Harmony outfit hardware kit for **Sunday**: `158 mm` floating thorn-ring Harmony halo with integrated "
            "reinforced `Ø3.25 mm` clear acrylic rod socket + universal snap-on headband mount clip, behind-ear curved feathered seraphim wing ear-cuffs, "
            "baroque thorn-cross collar clasp, curved choir shoulder epaulette mantle clasps, curved cathedral sash belt buckle, curved thorn sleeve cuffs, "
            "cathedral diamond coat buttons, ribbon finials, and waistcoat chain links."
        ),
        "parts": [
            {"id": "H01", "slug": "Floating_ThornRing_Harmony_Halo", "qty": 1, "hero": True, "symmetric": True, "is_halo": True, "infill_override": "100%", "zone": "Crown / Floating Halo", "mount": "Bottom-integrated reinforced Ø3.25 mm clear-rod socket", "plate_group": "main", "builder": c005_h01_floating_thorn_ring_halo},
            {"id": "H02", "slug": "Curved_Seraphim_Wing_EarCuff", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Ears / Behind-Ear (L/R)", "mount": "2 hidden underside 8.6 mm ear-cuff/wig-clip bridges + 4 eyelets", "plate_group": "main", "builder": c005_h02_curved_wing_ear_cuff},
            {"id": "H03", "slug": "Baroque_ThornCross_Collar_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Collar / Chest Center", "mount": "Recessed 28 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c005_h03_baroque_thorn_cross_collar_clasp},
            {"id": "H04", "slug": "Curved_Choir_Shoulder_Mantle_Clasp", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Coat Shoulders / Mantle (L/R)", "mount": "2 hidden underside 14 mm strap bridges + 4 closed eyelets", "plate_group": "main", "builder": c005_h04_curved_choir_shoulder_mantle_clasp},
            {"id": "P01", "slug": "Universal_Halo_Headband_Mount_Clip", "qty": 1, "shared_utility": True, "infill_override": "100%", "zone": "Headband / Wig Halo Rig", "mount": "Snap-on 12 mm headband C-channel + tilted Ø3.25 mm rod tower", "plate_group": "accent", "builder": lambda: build_halo_headband_mount_clip(12.0, 2.8, 3.25, 14.0)},
            {"id": "P02", "slug": "Cathedral_Diamond_Coat_Button", "qty": 8, "zone": "Coat Front & Cuffs", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(20.0, 5.0, style="cathedral_thorn", mount="stitch")},
            {"id": "P03", "slug": "ThornSpire_Ribbon_Finial", "qty": 4, "zone": "Scarf & Coat Ribbon Tails", "mount": "Top reinforced jump-ring eyelet (bail only)", "plate_group": "accent", "builder": lambda: motif_pendant_drop(18.0, 46.0, style="spear", z_top=5.0)},
            {"id": "P04", "slug": "Waistcoat_Choir_Chain_Link", "qty": 8, "zone": "Coat Draped Chain", "mount": "Interlocking pointed-oval Gothic chain ring", "plate_group": "accent", "builder": lambda: _make_chain_link_beveled(34.0, 18.0, 3.8, 5.0, shape="diamond_oval")},
            {"id": "P05", "slug": "Curved_Cathedral_Waist_Sash_Buckle", "qty": 1, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Front Waist Sash Belt", "mount": "Twin beveled 32 mm contoured sash-strap pass-through slots", "plate_group": "main", "builder": c005_p05_curved_cathedral_waist_buckle},
            {"id": "P06", "slug": "Curved_Choir_Sleeve_Cuff_Clasp", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Coat Sleeve Cuffs (L/R)", "mount": "2 hidden underside 10.4 mm elastic strap bridges", "plate_group": "main", "builder": lambda: _make_curved_cuff_clasp(78.0, 42.0, r_horiz=42.0, z_thick=6.2, style="thorn")},
        ],
    },
    {
        "code": "C006",
        "slug": "Robin",
        "name": "Robin (Penacony — Harmony)",
        "palette": ["#E8CC7A", "#6C5BA8"],
        "notes": (
            "Complete canonical Penacony Harmony singer outfit hardware kit for **Robin**: `148 mm` floating musical-ring celestial halo with "
            "`Ø3.25 mm` clear-rod socket + universal headband mount clip, head-curved treble-clef wing hair ornaments, curved pearl-bezel musical chest bow brooch, "
            "curved angel-wing back-dress bow clasp, curved harmonic neck choker, celestial skirt-hem starburst medallions, curved golden crescent wrist clasps, "
            "8-point celestial star dress studs, and ribbon drops."
        ),
        "parts": [
            {"id": "H01", "slug": "Floating_MusicalRing_Celestial_Halo", "qty": 1, "hero": True, "symmetric": True, "is_halo": True, "infill_override": "100%", "zone": "Crown / Floating Halo", "mount": "Bottom-integrated reinforced Ø3.25 mm clear-rod socket", "plate_group": "main", "builder": c006_h01_floating_musical_celestial_halo},
            {"id": "H02", "slug": "Curved_TrebleClef_Wing_HairOrnament", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Hair / Side Crown (L/R)", "mount": "2 hidden underside MW_66 hair-clip bridges + 4 closed eyelets", "plate_group": "main", "builder": c006_h02_curved_treble_wing_hair_ornament},
            {"id": "H03", "slug": "Curved_PearlBezel_Chest_Bow_Brooch", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Chest / Bodice Bow Center", "mount": "2 hidden underside MW_66 clip/brooch bridges + 4 closed eyelets", "plate_group": "main", "builder": c006_h03_curved_pearl_bezel_chest_brooch},
            {"id": "H04", "slug": "Curved_AngelWing_BackBow_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Back Dress / Waist Wing-Bow", "mount": "2 hidden underside 12 mm clip/brooch bridges + 4 closed eyelets", "plate_group": "main", "builder": c006_h04_curved_angel_wing_back_bow_clasp},
            {"id": "P01", "slug": "Universal_Halo_Headband_Mount_Clip", "qty": 1, "shared_utility": True, "infill_override": "100%", "zone": "Headband / Wig Halo Rig", "mount": "Snap-on 12 mm headband C-channel + tilted Ø3.25 mm rod tower", "plate_group": "accent", "builder": lambda: build_halo_headband_mount_clip(12.0, 2.8, 3.25, 11.0)},
            {"id": "P02", "slug": "Curved_Crescent_Wrist_Cuff_Clasp", "qty": 2, "curved": True, "needs_supports": True, "zone": "Glove / Wrist Cuffs (L/R)", "mount": "Hidden underside 8.4 mm elastic strap bridge", "plate_group": "main", "builder": c006_p02_curved_crescent_wrist_clasp},
            {"id": "P03", "slug": "Celestial_8Pt_Star_Dress_Stud", "qty": 8, "zone": "Dress Bodice & Skirt Trim", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(22.0, 5.0, style="star8", mount="stitch")},
            {"id": "P04", "slug": "StarPearl_Ribbon_Drop", "qty": 4, "zone": "Ribbon & Shawl Drops", "mount": "Top reinforced jump-ring eyelet (bail only)", "plate_group": "accent", "builder": lambda: motif_pendant_drop(20.0, 44.0, style="diamond", z_top=5.0)},
            {"id": "P05", "slug": "Curved_Harmonic_Choker_Yoke", "qty": 1, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Neck / Choker Collar", "mount": "2 hidden underside 9 mm neck-ribbon strap bridges", "plate_group": "main", "builder": c006_p05_curved_harmonic_choker_yoke},
            {"id": "P06", "slug": "Celestial_Skirt_Starburst_Medallion", "qty": 2, "zone": "Dress Skirt & Shawl Anchors (L/R)", "mount": "Recessed brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "accent", "builder": lambda: _make_hem_or_sash_medallion(82.0, 6.8, style="musical_star_pearl", mount="brooch_magnet")},
        ],
    },
    {
        "code": "C007",
        "slug": "Feixiao",
        "name": "Feixiao (Xianzhou Yaoqing)",
        "palette": ["#DFBA62", "#288A82"],
        "notes": (
            "Complete canonical Xianzhou Yaoqing General coat armor & jade hardware kit for **Feixiao**: 2-axis shoulder-contoured cloud-scroll pauldrons, "
            "waist-contoured lamellar belt armor plaque, carved jade-cloud ruyi collar clasp, forearm gauntlet wind-blade crests, carved jade sash buckle, "
            "coat-tail cloud medallions, tassel-jade belt drops, curved boot chevron armor plates, and Xianzhou coat frog clasps."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_CloudScroll_Shoulder_Pauldron", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulders (L/R)", "mount": "2 hidden underside 14 mm strap bridges + 4 closed eyelets", "plate_group": "main", "builder": c007_h01_curved_cloud_scroll_shoulder_pauldron},
            {"id": "H02", "slug": "Curved_WaistArmor_Lamellar_Plaque", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Front Waist Belt Armor", "mount": "3 hidden underside 14 mm webbing bridges + 6 closed eyelets", "plate_group": "main", "builder": c007_h02_curved_waist_armor_lamellar_plaque},
            {"id": "H03", "slug": "Carved_JadeCloud_Collar_Clasp", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Collar Center", "mount": "Recessed 28 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c007_h03_carved_jade_cloud_collar_clasp},
            {"id": "H04", "slug": "Curved_Yaoqing_Gauntlet_WindCrest", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms / Gauntlets (L/R)", "mount": "2 hidden underside 14 mm strap bridges + 4 closed eyelets", "plate_group": "main", "builder": c007_h04_curved_yaoqing_gauntlet_wind_crest},
            {"id": "P01", "slug": "TasselJade_Belt_Drop", "qty": 4, "zone": "Waist Belt Hanging Tassels", "mount": "Top reinforced jump-ring eyelet (bail only)", "plate_group": "accent", "builder": c007_p01_tassel_jade_belt_drop},
            {"id": "P02", "slug": "Curved_Boot_Chevron_Armor_Plate", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boots / Shin Guards (L/R)", "mount": "Hidden underside 6.8 mm strap/stitch bridge", "plate_group": "main", "builder": lambda: _make_curved_boot_chevron(48.0, 42.0, r_horiz=36.0, z_thick=5.4, double_tier=True)},
            {"id": "P03", "slug": "Xianzhou_Coat_Frog_Clasp", "qty": 6, "zone": "Coat Front Closure", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_coat_frog_clasp(40.0, 20.0, style="xianzhou")},
            {"id": "P04", "slug": "Carved_Jade_Sash_Buckle", "qty": 1, "zone": "Back Waist Sash Belt", "mount": "Twin beveled 28 mm webbing strap slots", "plate_group": "accent", "builder": lambda: _make_buckle_frame(66.0, 46.0, 6.4, webbing_w=28.0, style="oct_armor")},
            {"id": "P05", "slug": "Yaoqing_CoatTail_Cloud_Medallion", "qty": 2, "zone": "Coat-Tail Hem Anchors (L/R)", "mount": "Flush Ø8.2 mm rear magnet pocket + Z=0 stitch tunnel", "plate_group": "accent", "builder": lambda: _make_hem_or_sash_medallion(56.0, 6.4, style="xianzhou_cloud", mount="magnet_stitch")},
        ],
    },
    {
        "code": "C008",
        "slug": "Aglaea",
        "name": "Aglaea (Amphoreus)",
        "palette": ["#E5BE5E", "#ECE8DE"],
        "notes": (
            "Complete canonical Amphoreus Goldweaver drapery jewelry kit for **Aglaea**: head-contoured Greek gold laurel wreath crown "
            "with radiant 12-ray sunburst emblem & 3 pre-slotted MW_66 bridges, curved golden Amphoreus upper-arm cuffs, sunburst drapery chest fibula, "
            "curved Amphoreus waist drapery scroll yoke, curved golden sunburst choker, hip sunburst brooches, Greek-key meander belt plaques, "
            "curved ankle laurel clasps, and sculpted 3-leaf laurel hairpins."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_Greek_Laurel_Wreath_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Crown", "mount": "3 pre-slotted underside MW_66 wig-clip bridges + 6 closed eyelets", "plate_group": "main", "builder": c008_h01_curved_greek_laurel_crown},
            {"id": "H02", "slug": "Curved_Amphoreus_UpperArm_Cuff", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Upper Arms / Biceps (L/R)", "mount": "2 hidden underside 12 mm elastic strap bridges + 4 eyelets", "plate_group": "main", "builder": c008_h02_curved_golden_upper_arm_cuff},
            {"id": "H03", "slug": "Sunburst_Drapery_Chest_Fibula", "qty": 1, "hero": True, "symmetric": True, "zone": "Neckline / Chest Drapery", "mount": "Recessed 28 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c008_h03_sunburst_drapery_chest_fibula},
            {"id": "H04", "slug": "Curved_Amphoreus_Waist_Drapery_Yoke", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Front Waist / Gown Drapery", "mount": "3 hidden underside 12 mm clip/brooch bridges + 6 closed eyelets", "plate_group": "main", "builder": c008_h04_curved_amphoreus_waist_drapery_yoke},
            {"id": "P01", "slug": "Greek_Meander_Belt_Plaque", "qty": 6, "zone": "Waist Belt Band", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": c008_p01_greek_meander_belt_plaque},
            {"id": "P02", "slug": "Curved_Sandal_Ankle_Laurel_Clasp", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Sandal / Ankle Straps (L/R)", "mount": "Hidden underside 9.2 mm ankle-strap bridge", "plate_group": "main", "builder": c008_p02_curved_ankle_laurel_clasp},
            {"id": "P03", "slug": "Laurel_Leaf_Hairpin", "qty": 4, "zone": "Hair / Braid Accents", "mount": "Zero-support Z=0 recessed MW_66 hair-clip tunnel", "plate_group": "accent", "builder": c008_p03_laurel_leaf_hairpin},
            {"id": "P04", "slug": "Curved_Golden_Sunburst_Choker", "qty": 1, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Neck / Choker Torque", "mount": "2 hidden underside 9.2 mm neck-ribbon strap bridges", "plate_group": "main", "builder": c008_p04_curved_golden_choker_collar},
            {"id": "P05", "slug": "SunLaurel_Gown_Hip_Brooch", "qty": 2, "zone": "Gown Hip Drapery Anchors (L/R)", "mount": "Recessed brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "accent", "builder": lambda: _make_hem_or_sash_medallion(76.0, 6.8, style="amphoreus_laurel_sun", mount="brooch_magnet")},
            {"id": "P06", "slug": "Curved_Gown_Shoulder_Laurel_Clasp", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Gown Shoulder Drapery Straps (L/R)", "mount": "2 hidden underside 10.4 mm elastic/strap bridges", "plate_group": "main", "builder": lambda: _make_curved_cuff_clasp(86.0, 48.0, r_horiz=52.0, z_thick=6.6, style="solar")},
        ],
    },
    {
        "code": "C009",
        "slug": "Anaxa",
        "name": "Anaxa (Amphoreus)",
        "palette": ["#D9B45A", "#23787A"],
        "notes": (
            "Complete canonical Amphoreus scholar/alchemist hardware kit for **Anaxa**: adult orbital mannequin-fitted ergonomic alchemy eye-patch "
            "(included in BOTH Rigged 2-bridge elastic version AND Clean spirit-gum version with verified exact +2 genus!), geometric astrolabe compass "
            "chest brooch, neck-contoured scholar collar torque clasp, curved alchemical forearm cuffs, astrolabe belt buckle, coat-hem compass medallions, "
            "monocle-chain links, alchemy lapel studs, and scholar coat clasps."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_Alchemy_EyePatch_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "expected_n_bridges": 2, "zone": "Face / Left Eye (Mannequin-Fitted)", "mount": "2 exact-genus underside 10.4 mm elastic strap bridges", "plate_group": "main", "builder": lambda: c009_h01_curved_alchemy_eyepatch(with_rig=True)},
            {"id": "H01B", "slug": "Curved_Alchemy_EyePatch_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Face / Left Eye (Optional Clean Shell)", "mount": "Smooth concave underside (spirit gum / custom strap)", "plate_group": "main", "builder": lambda: c009_h01_curved_alchemy_eyepatch(with_rig=False)},
            {"id": "H02", "slug": "Astrolabe_Compass_Chest_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Coat Crest", "mount": "Recessed 28 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c009_h02_astrolabe_compass_chest_brooch},
            {"id": "H03", "slug": "Curved_Scholar_Collar_Torque", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Neck / Collar Yoke", "mount": "2 hidden underside MW_66 collar-clip bridges + 4 eyelets", "plate_group": "main", "builder": c009_h03_curved_scholar_collar_torque},
            {"id": "P01", "slug": "Monocle_Coat_Chain_Link", "qty": 8, "zone": "Monocle & Coat Chain", "mount": "Interlocking beveled alchemy chain ring", "plate_group": "accent", "builder": lambda: _make_chain_link_beveled(30.0, 16.0, 3.6, 4.8, shape="diamond_oval")},
            {"id": "P02", "slug": "Alchemy_Compass_Lapel_Stud", "qty": 6, "zone": "Coat Lapels & Sleeves", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(20.0, 5.0, style="alchemy_compass", mount="stitch")},
            {"id": "P03", "slug": "Scholar_Coat_Clasp", "qty": 4, "zone": "Coat Front Closure", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_coat_frog_clasp(42.0, 22.0, style="scholar")},
            {"id": "P04", "slug": "Curved_Alchemical_Forearm_Cuff", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists / Sleeve Cuffs (L/R)", "mount": "2 hidden underside 10.4 mm elastic strap bridges", "plate_group": "main", "builder": lambda: _make_curved_cuff_clasp(76.0, 44.0, r_horiz=40.0, z_thick=6.2, style="fluted")},
            {"id": "P05", "slug": "Scholar_Astrolabe_Belt_Buckle", "qty": 1, "zone": "Waist Coat Belt", "mount": "Twin beveled 28 mm leather-belt strap slots", "plate_group": "accent", "builder": lambda: _make_buckle_frame(68.0, 46.0, 6.4, webbing_w=28.0, style="oct_armor")},
            {"id": "P06", "slug": "Alchemy_CoatHem_Compass_Medallion", "qty": 2, "zone": "Coat-Tail Hem Anchors (L/R)", "mount": "Flush Ø8.2 mm rear magnet pocket + Z=0 stitch tunnel", "plate_group": "accent", "builder": lambda: _make_hem_or_sash_medallion(56.0, 6.4, style="astrolabe_compass", mount="magnet_stitch")},
        ],
    },
    {
        "code": "C010",
        "slug": "Kafka",
        "name": "Kafka (Stellaron Hunters)",
        "palette": ["#D6AE5C", "#5A1E34"],
        "notes": (
            "Complete canonical Stellaron Hunter outfit hardware kit for **Kafka**: adult mannequin-contoured `IPD=64 mm` spider-web biker sunglasses, "
            "sculpted geometric spider-crest lapel/coat brooch, leg-contoured thigh/boot harness strap buckles, curved back-coat spider-filigree shoulder yoke, "
            "Stellaron waist-belt armor buckle, curved glove-cuff spider-web clasps, jacket chain clasps, spider-hourglass cuff studs, and collar pinch tips + clips."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_SpiderWeb_Biker_Sunglasses_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Face / Headband Sunglasses (IPD=64 mm)", "mount": "Twin underside 12 mm temple elastic/arm bridges", "plate_group": "main", "builder": c010_h01_curved_spiderweb_biker_sunglasses},
            {"id": "H02", "slug": "Sculpted_SpiderCrest_Coat_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Coat Lapel / Chest Spider Emblem", "mount": "Recessed 28 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c010_h02_sculpted_spider_crest_brooch},
            {"id": "H03", "slug": "Curved_ThighBoot_Strap_Buckle", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Thigh & Boot Harness Straps (L/R)", "mount": "Twin beveled 28 mm contoured leather-strap pass-through slots", "plate_group": "main", "builder": c010_h03_curved_thigh_boot_strap_buckle},
            {"id": "H04", "slug": "Curved_BackCoat_SpiderFiligree_Yoke", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Upper Back Coat Yoke", "mount": "3 hidden underside 12 mm clip/stitch bridges + 6 closed eyelets", "plate_group": "main", "builder": c010_h04_curved_backcoat_spider_yoke},
            {"id": "P01", "slug": "Jacket_Chain_Clasp", "qty": 4, "zone": "Coat Shoulder & Hem Chains", "mount": "Top jump-ring bail + zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": c010_p01_jacket_chain_clasp},
            {"id": "P02", "slug": "SpiderDiamond_Cuff_Stud", "qty": 6, "zone": "Gloves, Cuffs & Coat Trim", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(20.0, 5.0, style="hourglass", mount="stitch")},
            {"id": "P03", "slug": "Gothic_Collar_Pinch_Tip", "qty": 2, "zone": "Shirt Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main", "builder": lambda: _make_themed_collar_tip("spider_hourglass")},
            {"id": "P04", "slug": "ClickIn_Collar_Pinch_Clip", "qty": 2, "shared_utility": True, "infill_override": "100%", "zone": "Collar Tip Hardware (Flat-Print)", "mount": "Support-free click-in collar spring U-clip", "plate_group": "accent", "builder": build_click_in_collar_pinch_clip},
            {"id": "P05", "slug": "Stellaron_WaistBelt_Armor_Buckle", "qty": 1, "zone": "Waist Harness Belt", "mount": "Twin beveled 30 mm leather-belt strap slots", "plate_group": "accent", "builder": lambda: _make_buckle_frame(86.0, 56.0, 7.0, webbing_w=30.0, style="hex_winged")},
            {"id": "P06", "slug": "Curved_GloveCuff_SpiderWeb_Clasp", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Glove / Wrist Cuffs (L/R)", "mount": "2 hidden underside 10.4 mm elastic strap bridges", "plate_group": "main", "builder": lambda: _make_curved_cuff_clasp(82.0, 48.0, r_horiz=44.0, z_thick=6.6, style="web")},
        ],
    },
    {
        "code": "C011",
        "slug": "Acheron",
        "name": "Acheron (Galaxy Ranger)",
        "palette": ["#C9CDD8", "#5E2846"],
        "notes": (
            "Complete canonical Galaxy Ranger outfit armor & hardware kit for **Acheron**: 2-axis shoulder-contoured Oni-knot geometric clasp, "
            "head-contoured 5-blade stylized higanbana petal hair ornament, hip-contoured leather-strap belt buckle, forearm Nihility bracer guards, "
            "crimson-blossom collar brooch, Nihility obi-sash medallions, chamfered thigh-strap keepers, curved boot chevron guards, and cord aglets."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_OniKnot_Shoulder_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Left Shoulder Armor Clasp", "mount": "2 hidden underside 10.4 mm strap bridges + 4 closed eyelets", "plate_group": "main", "builder": c011_h01_curved_oni_knot_shoulder_clasp},
            {"id": "H02", "slug": "Curved_PetalBlade_Hair_Ornament", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Hair / Side Crown", "mount": "2 hidden underside MW_66 hair-clip bridges + 4 closed eyelets", "plate_group": "main", "builder": c011_h02_curved_petal_blade_hair_ornament},
            {"id": "H03", "slug": "Curved_Hip_LeatherStrap_Belt_Buckle", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Hip / Waist Leather Belt", "mount": "Twin beveled 30 mm contoured leather-strap pass-through slots", "plate_group": "main", "builder": c011_h03_curved_hip_leather_belt_buckle},
            {"id": "H04", "slug": "Curved_Forearm_Nihility_Bracer_Guard", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms / Sleeve Guards (L/R)", "mount": "2 hidden underside 14 mm strap bridges + 4 closed eyelets", "plate_group": "main", "builder": c011_h04_curved_forearm_nihility_bracer},
            {"id": "P01", "slug": "Thigh_Strap_Keeper", "qty": 4, "zone": "Thigh & Waist Harness Straps", "mount": "Beveled 26 mm webbing strap pass-through loop", "plate_group": "accent", "builder": c011_p01_thigh_strap_keeper},
            {"id": "P02", "slug": "Curved_Boot_Chevron_Guard", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boots / Shin Armor (L/R)", "mount": "Hidden underside 6.8 mm strap/stitch bridge", "plate_group": "main", "builder": lambda: _make_curved_boot_chevron(50.0, 44.0, r_horiz=36.0, z_thick=5.6, double_tier=False)},
            {"id": "P03", "slug": "Fluted_Galaxy_Cord_Aglet", "qty": 4, "zone": "Waist Sash & Lanyard Cord Ends", "mount": "Internal knot-retention chamber (aglet)", "plate_group": "accent", "builder": lambda: motif_cord_aglet(11.0, 25.0)},
            {"id": "P04", "slug": "CrimsonBlossom_Collar_Brooch", "qty": 1, "symmetric": True, "zone": "Collar / Choker Center", "mount": "Recessed 26 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "accent", "builder": c011_p04_crimson_blossom_collar_brooch},
            {"id": "P05", "slug": "Nihility_ObiSash_Medallion", "qty": 2, "zone": "Obi Sash & Coat-Hem Anchors (L/R)", "mount": "Flush Ø8.2 mm rear magnet pocket + Z=0 stitch tunnel", "plate_group": "accent", "builder": lambda: _make_hem_or_sash_medallion(58.0, 6.4, style="oct_slash", mount="magnet_stitch")},
        ],
    },
    {
        "code": "C012",
        "slug": "Firefly",
        "name": "Firefly (Stellaron Hunters)",
        "palette": ["#DFBE68", "#45B8A2"],
        "notes": (
            "Complete canonical Penacony Stellaron Hunter outfit hardware kit for **Firefly**: head-contoured twin-wing ribbon headband crest, "
            "SAM / Glamoth geometric heraldic chest brooch, curved coat lapel frog-clasp pair, curved back-cape Glamoth ribbon-wing clasp, "
            "curved firefly boot-cuff clasps, Glamoth cape-hem emerald plaques, waist belt buckle, beveled sailor collar tips + clips, and cuff buttons."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_TwinWing_Ribbon_Headband_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Headband / Ribbon Hairbow", "mount": "3 hidden underside MW_66 headband/wig-clip bridges + 6 eyelets", "plate_group": "main", "builder": c012_h01_curved_twin_wing_headband_crest},
            {"id": "H02", "slug": "SAM_Heraldic_Chest_Brooch", "qty": 1, "hero": True, "symmetric": True, "zone": "Chest / Collar Bow Center", "mount": "Recessed 26 mm brooch pin bay + Ø8.2 mm rear magnet pocket", "plate_group": "main", "builder": c012_h02_sam_heraldic_chest_brooch},
            {"id": "H03", "slug": "Curved_Coat_Lapel_Frog_Clasp", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Cropped Coat Lapels (L/R)", "mount": "2 hidden underside 8.8 mm stitch/clip bridges + 4 closed eyelets", "plate_group": "main", "builder": c012_h03_curved_coat_lapel_frog_clasp},
            {"id": "H04", "slug": "Curved_BackCape_Glamoth_Wing_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Upper Back Cape Ribbon Clasp", "mount": "3 hidden underside MW_66 clip/brooch bridges + 6 closed eyelets", "plate_group": "main", "builder": c012_h04_curved_backcape_glamoth_clasp},
            {"id": "P01", "slug": "Glamoth_Waist_Belt_Buckle", "qty": 1, "zone": "Waist Dress Belt", "mount": "Twin beveled 24 mm dress-belt strap slots", "plate_group": "accent", "builder": lambda: _make_buckle_frame(54.0, 36.0, 5.8, webbing_w=24.0, style="hex_winged")},
            {"id": "P02", "slug": "Glamoth_Collar_Pinch_Tip", "qty": 2, "zone": "Sailor Collar Tips (L/R)", "mount": "Hidden rear click-in collar pinch-clip slot", "plate_group": "main", "builder": lambda: motif_collar_tip_spear(26.0, 34.0, with_clip_slot=True)},
            {"id": "P03", "slug": "EmeraldFacet_Sleeve_Cuff_Button", "qty": 6, "zone": "Sleeve Cuffs & Skirt Trim", "mount": "Zero-support Z=0 flush stitch tunnel", "plate_group": "accent", "builder": lambda: _make_faceted_stud(20.0, 5.0, style="round_bezel", mount="stitch")},
            {"id": "P04", "slug": "ClickIn_Collar_Pinch_Clip", "qty": 2, "shared_utility": True, "infill_override": "100%", "zone": "Collar Tip Hardware (Flat-Print)", "mount": "Support-free click-in collar spring U-clip", "plate_group": "accent", "builder": build_click_in_collar_pinch_clip},
            {"id": "P05", "slug": "Curved_Firefly_BootCuff_Clasp", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boots / Ankle Cuffs (L/R)", "mount": "Twin beveled 26 mm contoured strap pass-through slots", "plate_group": "main", "builder": lambda: _make_curved_buckle_frame(72.0, 46.0, r_horiz=46.0, z_thick=6.4, webbing_w=26.0, center_motif="diamond")},
            {"id": "P06", "slug": "Glamoth_CapeHem_Emerald_Plaque", "qty": 2, "zone": "Cape Hem Anchors (L/R)", "mount": "Flush Ø8.2 mm rear magnet pocket + Z=0 stitch tunnel", "plate_group": "accent", "builder": lambda: _make_hem_or_sash_medallion(66.0, 6.4, style="hex_shield", mount="magnet_stitch")},
        ],
    },
]


def build_batch_heroes_collage(codes: list[str], out_path: Path) -> Path | None:
    """Stitch all completed `05_MW_101_Cxxx_Bespoke_Heroes_Proof.png` into ONE compact 1280px visual QA collage."""
    from PIL import Image, ImageDraw

    series_root = get_series_root("MW_101")
    tiles: list[tuple[str, Path]] = []
    for spec in CHARACTER_SPECS:
        code = spec["code"]
        if codes and code not in codes:
            continue
        char_dir = series_root / f"{code}_{spec['slug']}_Accessories"
        png = char_dir / "07_Real_Print_Photos" / f"05_MW_101_{code}_Bespoke_Heroes_Proof.png"
        if png.exists():
            tiles.append((f"{code} {spec['slug']}", png))
    if not tiles:
        return None

    cols = 2
    rows = (len(tiles) + cols - 1) // cols
    cell_w, cell_h = 640, 390
    hdr = 40
    canvas = Image.new("RGB", (cols * cell_w, hdr + rows * cell_h), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr], fill=(28, 34, 48))
    draw.text((12, 12), f"MW_101 Honkai: Star Rail Batch 1 (C001-C012) — Bespoke Heroes Visual QA ({len(tiles)} packs)", fill=(255, 226, 122))

    for i, (lbl, p) in enumerate(tiles):
        r, c = divmod(i, cols)
        x0, y0 = c * cell_w, hdr + r * cell_h
        im = Image.open(p).convert("RGB")
        im.thumbnail((cell_w - 8, cell_h - 8), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))
        draw.rectangle([x0 + 2, y0 + 2, x0 + cell_w - 2, y0 + cell_h - 2], outline=(62, 72, 96), width=1)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=88)
    print(f"\n[COLLAGE] Saved 1280px Heroes QA Collage: {out_path}", flush=True)
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Build MW_101 Honkai: Star Rail Batch 1 (C001-C012)")
    parser.add_argument("--only", nargs="*", default=[], help="Optional character codes to build, e.g. C001 C005")
    parser.add_argument("--no-render", action="store_true", help="Skip Blender renders (fast geometry/QA dry run)")
    parser.add_argument("--no-collage", action="store_true", help="Skip building 1280px heroes QA collage")
    args = parser.parse_args()

    only_set = {c.upper() for c in args.only}
    specs = [s for s in CHARACTER_SPECS if (not only_set or s["code"].upper() in only_set)]

    summary_rows: list[dict[str, Any]] = []
    for spec in specs:
        man = run_series_character_build(
            "MW_101",
            spec,
            render_blender=not args.no_render,
            write_listing=True,
            strict_qa=True,
            rebuild_series_index_after=False,  # Zero-collision with sibling Worker 1B!
        )
        hero_cnt = sum(1 for p in man["pieces"] if p.get("mw99_bespoke_hero") or str(p["id"]).startswith("H"))
        b3 = man.get("bambu_3mf_profile") or {}
        summary_rows.append({
            "code": man["code"],
            "name": man["character"],
            "stls": man["total_unique_stls"],
            "heroes": hero_cnt,
            "pcs": man["total_printed_pieces"],
            "pla_g": man["total_full_costume_pla_g"],
            "plates": b3.get("plate_count", 0),
            "qa": "PASS" if man.get("qa_audit", {}).get("passed") else "FAIL",
        })

    dist = audit_series_distinctness(get_series_root("MW_101"))
    print(
        f"\n[DISTINCTNESS] Scanned {dist['characters_scanned']} chars / {dist['heroes_scanned']} heroes | "
        f"duplicates={len(dist['duplicates'])} | passed={dist['passed']}",
        flush=True,
    )
    if not dist["passed"]:
        for dup in dist["duplicates"]:
            print(f"  [DUP] {dup}", flush=True)
        raise RuntimeError("Cross-character duplicate hero detected!")

    if not args.no_render and not args.no_collage:
        collage_out = Path(tempfile.gettempdir()) / "mw101_b1_heroes_collage.jpg"
        build_batch_heroes_collage([s["code"] for s in specs], collage_out)

    print("\n" + "=" * 96)
    print(f"{'Code':6s} | {'Character':38s} | {'STLs':4s} | {'Hero':4s} | {'Pcs':4s} | {'PLA g':7s} | {'Plates':6s} | {'QA':4s}")
    print("-" * 96)
    for r in summary_rows:
        print(
            f"{r['code']:6s} | {r['name'][:38]:38s} | {r['stls']:4d} | {r['heroes']:4d} | "
            f"{r['pcs']:4d} | {r['pla_g']:7.1f} | {r['plates']:6d} | {r['qa']:4s}"
        )
    print("=" * 96)


if __name__ == "__main__":
    main()
