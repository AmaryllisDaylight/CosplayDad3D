#!/usr/bin/env python3
"""
MW_102 — Wuthering Waves Engineered Cosplay Accessories Series (`C001`–`C016`)
=============================================================================
16 Canonical Characters · 48 Bespoke Orthographic Hero STLs · 50 Modular Hardware STLs
Zero Tripo 3D · Zero Clear/Resin Parts · 100% Watertight 2-Manifold Parametric CAD
CLI-Verified Native Bambu Studio Multi-Plate `.3mf` + Headless Blender 5.2 Proofs.

Usage:
  python scripts/mw102_wuwa_c001_c016.py                 # Build all 16 characters + series index
  python scripts/mw102_wuwa_c001_c016.py --only C001 C002
  python scripts/mw102_wuwa_c001_c016.py --pull-refs     # Re-verify canonical refs first
  python scripts/mw102_wuwa_c001_c016.py --dry-geometry  # Fast geometry/manifold QA without Blender/.3mf
"""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
import time
from pathlib import Path

import build123d as bd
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
    build_crescent_moon_tiara,
    build_laurel_leaf_blade,
)
from cosplay_ref_puller import CharacterRefQuery, pull_series_references
from cosplay_series_engine import (
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _bd_to_manifold,
    _beveled_poly as _shared_beveled_poly,
    _beveled_slot_cutter,
    _chamfered_box,
    _gear_polygon,
    _hex_bolt_boss,
    make_chamfered_faction_badge,
    make_tactical_qr_buckle,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_click_in_clip_slot,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    build_click_in_collar_pinch_clip,
    clip_flat_back,
    make_beveled_frame_ring,
    make_faceted_kite_gem,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    mirror_x_union,
    union_all,
)
from mw100_motifs import (
    _beveled_slab_from_poly,
    _open_beveled_frame_from_poly,
    _rosette_petal_poly,
    _star_poly,
    _teardrop_poly,
    apply_standard_mount,
    motif_bell_ornament,
    motif_belt_buckle_frame,
    motif_chain_cuff_link,
    motif_collar_tip_spear,
    motif_cord_aglet,
    motif_faceted_stud_or_button,
    motif_pendant_drop,
    motif_ring_or_bangle,
    motif_rosette_flower_clasp,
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
    make_mw99_rear_bridge_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    mirror_loop_L_to_R,
    mirror_x,
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_102"


# ===========================================================================
# SHARED SCULPTING & SAFETY HELPERS (Zero-Defect, High-Res, 1-Island)
# ===========================================================================
def _ensure_ccw(pts: np.ndarray) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    if float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) < 0.0:
        arr = arr[::-1].copy()
    return arr


def _ribbon_lr_from_centerline(center_pts, half_widths, n_out: int = 24) -> tuple[np.ndarray, np.ndarray]:
    """Generate strictly non-crossing perpendicular L/R rails from a smooth C^2 centerline & half-width profile."""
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
    w = np.maximum(cs_w(ts), 0.6)
    pL = np.column_stack([px + w * nx, py + w * ny])
    pR = np.column_stack([px - w * nx, py - w * ny])
    return pL, pR


def _bd_beveled_poly(pts, z_thick: float = 5.0, bevel: float = 1.0, z_base: float = 0.0, name: str = "bd_bev") -> mf.Manifold:
    """True BREP chamfered polygon extrusion via build123d (0.00 mm² SI even after dome wrap!)."""
    import build123d as bd
    pts2 = [(float(p[0]), float(p[1])) for p in _ensure_ccw(np.asarray(pts, dtype=np.float64))]
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XY.offset(float(z_base))):
            bd.Polygon(*pts2, align=None)
        bd.extrude(amount=float(z_thick))
        top_edges = bp.edges().filter_by(lambda e: abs(e.center().Z - (z_base + z_thick)) < 1e-3)
        bd.chamfer(top_edges, length=min(float(bevel), 0.42 * float(z_thick)))
    return _bd_to_manifold(bp.part, tol=0.04, ang_tol=0.15, name=name)


def _circle_ring_pts(
    r_in: float, r_out: float, n: int = 84, cx: float = 0.0, cy: float = 0.0, ry_scale: float = 1.0
) -> tuple[np.ndarray, np.ndarray]:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    p_in = np.column_stack([cx + r_in * ca, cy + r_in * ry_scale * sa])
    p_out = np.column_stack([cx + r_out * ca, cy + r_out * ry_scale * sa])
    return p_in, p_out


def _rot_pts(pts: np.ndarray, deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    arr = np.asarray(pts, dtype=np.float64)
    return np.column_stack([c * arr[:, 0] - s * arr[:, 1], s * arr[:, 0] + c * arr[:, 1]])


def _sym_poly_from_right(right_pts: list[tuple[float, float]]) -> np.ndarray:
    """Build exact CCW symmetric polygon from right-side contour (top X=0 -> right -> bottom X=0)."""
    pts = [(float(x), float(y)) for x, y in right_pts]
    for x, y in reversed(right_pts[1:-1]):
        if abs(x) > 1e-4:
            pts.append((-float(x), float(y)))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _build_ergonomic_collar_pinch_clip() -> mf.Manifold:
    """
    Ergonomic filleted click-in collar pinch clip matching exact MW_100 collar-tip slot dimensions
    (tang_w=5.0, tang_thick=1.75, tang_len=8.2, fabric_gap=1.45) with rounded stress-relief U-bend
    and 3 smooth domed thumb-grip beads on the outer spring jaw (0 supports, prints flat on Z=0).
    """
    base = build_click_in_collar_pinch_clip()
    bb = base.bounding_box()
    # Add 3 smooth domed thumb-grip beads along the outer spring-jaw back face (flush on Z=0..5)
    # and a rounded U-bend reinforcement bead (outside the snap tang & fabric channel!)
    grips = []
    for gx in (5.0, 9.5, 14.0):
        b = make_domed_bead_mm(gx, bb[1] + 0.85, 1.8, 0.95, z_base=0.0, z_foot=3.8, z_peak=5.0, n_ang=20, n_rad=6)
        grips.append(b)
    # Rounded outer thumb-tab bead at the outer spring jaw flank (y = bb[1] + 0.9)
    u_bead = make_domed_bead_mm(1.5, bb[1] + 1.8, 1.35, 1.35, z_base=0.0, z_foot=3.8, z_peak=5.0, n_ang=20, n_rad=6)
    m = clip_flat_back(union_all([base, u_bead] + grips), z_min=0.0)
    # Keep strictly within Z <= 5.05 mm so it slides cleanly with zero overhang
    bb2 = m.bounding_box()
    return m.translate([-bb2[0], -bb2[1], -bb2[2]])


def _curved_wrap_with_clean_bridges(
    m_flat: mf.Manifold,
    r_horiz: float,
    r_vert: float | None,
    bridges: list[tuple[float, float, float, float, float, str]],
    max_edge_mm: float = 2.0,
) -> mf.Manifold:
    """
    Wrap a flat sculpted hero onto an ergonomic 1-axis or 2-axis surface with
    MW_99 pre-slotted underside bridges + closed eyelets, strictly grounded Face-UP (+Z) on Z=0.
    """
    return apply_mw99_dome_wrap(
        clip_flat_back_mm(m_flat),
        r_horiz=r_horiz,
        r_vert=r_vert,
        bridges=bridges,
        max_edge_mm=max_edge_mm,
    )


def _make_faceted_petal_ribbon(
    cx: float, cy: float, length: float, width: float, ang_deg: float,
    z_foot: float = 1.8, z_peak: float = 7.2, z_base: float = -1.4,
    curve_x: float = 0.0,
) -> mf.Manifold:
    """Sculpted C^2 flower/feather/scroll petal radiating outward along `ang_deg` from (cx, cy)."""
    hw = 0.5 * width
    L = length
    L_pts = np.array([
        [-0.22 * hw, 0.0],
        [-0.78 * hw + 0.15 * curve_x, 0.28 * L],
        [-1.00 * hw + 0.45 * curve_x, 0.58 * L],
        [-0.62 * hw + 0.80 * curve_x, 0.84 * L],
        [-0.10 * hw + curve_x, L],
    ], dtype=np.float64)
    R_pts = np.array([
        [0.22 * hw, 0.0],
        [0.78 * hw + 0.15 * curve_x, 0.28 * L],
        [1.00 * hw + 0.45 * curve_x, 0.58 * L],
        [0.62 * hw + 0.80 * curve_x, 0.84 * L],
        [0.10 * hw + curve_x, L],
    ], dtype=np.float64)
    L_rot = _rot_pts(L_pts, ang_deg - 90.0) + np.array([cx, cy])
    R_rot = _rot_pts(R_pts, ang_deg - 90.0) + np.array([cx, cy])

    def _prof(s, u, w_mm):
        zp = z_peak * (0.72 + 0.28 * math.sin(s * math.pi * 0.85)) * (1.0 - 0.30 * (s ** 1.8))
        d = np.abs(2.0 * u - 1.0)
        keel = np.exp(-np.power(d / 0.30, 1.7))
        flute = -0.18 * np.exp(-np.power((d - 0.58) / 0.20, 2.0))
        lip = 0.24 * np.exp(-np.power((d - 0.86) / 0.13, 2.0))
        arch = np.power(np.maximum(0.0, 1.0 - d * d), 0.55)
        h = np.clip(0.45 * arch + 0.55 * keel + flute + lip, 0.0, 1.0)
        return z_foot + (zp - z_foot) * h

    return build_sculpted_ribbon_mm(L_rot, R_rot, _prof, n_s=40, n_u=22, z_base=z_base, min_tip_w_mm=0.9, name="petal")


def _make_cloud_scroll_pair(
    x_start: float, y_base: float, span_x: float, height_y: float,
    z_foot: float = 1.8, z_peak: float = 6.4, z_base: float = -1.2,
) -> mf.Manifold:
    """Symmetrical Huanglong Xiangyun cloud-scroll C^2 ribbon volute (mirrored L/R)."""
    L_pts = np.array([
        [x_start, y_base - 2.4],
        [x_start + 0.38 * span_x, y_base + 0.12 * height_y],
        [x_start + 0.78 * span_x, y_base + 0.62 * height_y],
        [x_start + 1.00 * span_x, y_base + 0.24 * height_y],
        [x_start + 0.74 * span_x, y_base - 0.28 * height_y],
        [x_start + 0.56 * span_x, y_base + 0.04 * height_y],
    ], dtype=np.float64)
    R_pts = np.array([
        [x_start, y_base + 3.2],
        [x_start + 0.34 * span_x, y_base + 0.44 * height_y],
        [x_start + 0.72 * span_x, y_base + 0.94 * height_y],
        [x_start + 1.14 * span_x, y_base + 0.34 * height_y],
        [x_start + 0.82 * span_x, y_base - 0.52 * height_y],
        [x_start + 0.48 * span_x, y_base - 0.10 * height_y],
    ], dtype=np.float64)
    vol_r = build_sculpted_ribbon_mm(
        L_pts, R_pts,
        prof_baroque_keel(z_foot=z_foot, z_peak_fn=lambda s: z_peak * (1.0 - 0.26 * s), sharpness=0.52),
        n_s=64, n_u=24, z_base=z_base, min_tip_w_mm=1.6, name="cloud_volute",
    )
    bead_r = make_domed_bead_mm(
        x_start + 0.66 * span_x, y_base + 0.06 * height_y, 3.4, 3.4,
        z_base=z_base, z_foot=z_foot + 0.8, z_peak=z_peak + 0.8, n_ang=24, n_rad=8,
    )
    return mirror_x_union(vol_r + bead_r)


def _make_strap_keeper(w_mm: float = 28.0, h_mm: float = 14.0, z_top: float = 6.0, style: str = "tech") -> mf.Manifold:
    """Clean chamfered cosplay belt/strap keeper loop with top decorative groove (0 supports)."""
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    c = 2.4 if style == "tech" else 1.4
    pts = np.array([
        [-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c],
        [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c],
    ], dtype=np.float64)
    body = _beveled_polygon_prism(pts, z_thick=z_top, bevel=1.1, z_base=0.0, name="keeper_body")
    slot = _beveled_slot_cutter(w_mm - 8.4, h_mm - 6.8, 0.0, z_top, flare=0.7, cx=0.0, cy=0.0)
    grooves = _chamfered_box(w_mm + 2.0, 2.0, 1.4, bevel=0.3, cx=0.0, cy=0.0, z0=z_top - 0.9)
    res = clip_flat_back((body - slot) - grooves, z_min=0.0)
    if style == "tech":
        res = res + _hex_bolt_boss(-hw + 2.6, 0.0, 1.7, z_top - 1.6, z_top + 0.4) + _hex_bolt_boss(hw - 2.6, 0.0, 1.7, z_top - 1.6, z_top + 0.4)
    else:
        res = res + make_domed_bead_mm(-hw + 2.5, 0.0, 1.6, 1.6, z_base=2.0, z_foot=z_top - 0.4, z_peak=z_top + 0.7, n_ang=18, n_rad=6)
        res = res + make_domed_bead_mm(hw - 2.5, 0.0, 1.6, 1.6, z_base=2.0, z_foot=z_top - 0.4, z_peak=z_top + 0.7, n_ang=18, n_rad=6)
    return res


# ===========================================================================
# CANONICAL REFERENCE QUERIES (16 / 16 Verified Default Outfits)
# ===========================================================================
def get_mw102_reference_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery("C001", "Cartethyia_Fleurdelys", "Cartethyia / Fleurdelys", ["cartethyia", "fleurdelys"], wiki_titles=["Cartethyia", "Fleurdelys"]),
        CharacterRefQuery("C002", "The_Shorekeeper", "The Shorekeeper", ["shorekeeper"], extra_deny=["all that resonates", "dreamtide", "fanart", "oath", "waterside", "wuxia", "ballet", "kfc"], wiki_titles=["The Shorekeeper"]),
        CharacterRefQuery("C003", "Zani", "Zani", ["zani"], extra_deny=["blazing justice"], wiki_titles=["Zani"]),
        CharacterRefQuery("C004", "Carlotta", "Carlotta", ["carlotta"], extra_deny=["long grey hair"], wiki_titles=["Carlotta"]),
        CharacterRefQuery("C005", "Phoebe", "Phoebe", ["phoebe"], extra_deny=["brant"], wiki_titles=["Phoebe"]),
        CharacterRefQuery("C006", "Brant", "Brant", ["brant"], wiki_titles=["Brant"]),
        CharacterRefQuery("C007", "Cantarella", "Cantarella", ["cantarella"], wiki_titles=["Cantarella"]),
        CharacterRefQuery("C008", "Phrolova", "Phrolova", ["phrolova"], extra_deny=["white dress", "white melody", "hanfu", "fanart", "opera phantom", "night tales", "wuxia", "oiran", "witch", "dark bride"], wiki_titles=["Phrolova"]),
        CharacterRefQuery("C009", "Changli", "Changli", ["changli"], extra_deny=["fanart", "chinese style"], wiki_titles=["Changli"]),
        CharacterRefQuery("C010", "Camellya", "Camellya", ["camellya"], extra_deny=["changli"], wiki_titles=["Camellya"]),
        CharacterRefQuery("C011", "Jinhsi", "Jinhsi", ["jinhsi"], extra_deny=["peach blossom", "changli"], wiki_titles=["Jinhsi"]),
        CharacterRefQuery("C012", "Rover", "Rover (Male & Female)", ["rover"], extra_deny=["perpetual spark", "night tales"], wiki_titles=["Rover"]),
        CharacterRefQuery("C013", "Iuno", "Iuno", ["iuno"], extra_deny=["wuxia", "fanart"], wiki_titles=["Iuno"]),
        CharacterRefQuery("C014", "Chisa", "Chisa", ["chisa"], extra_deny=["fallen wonderland", "peach parfait"], wiki_titles=["Chisa"]),
        CharacterRefQuery("C015", "Yinlin", "Yinlin", ["yinlin"], wiki_titles=["Yinlin"]),
        CharacterRefQuery(
            "C016", "Xiangli_Yao", "Xiangli Yao",
            ["xiangli yao", "xiangli"],
            direct_urls=[
                ("prydwen_full", "https://cdn.prydwen.gg/images/wuthering-waves/characters/xiangli-yao_full.webp"),
                ("prydwen_card", "https://cdn.prydwen.gg/images/wuthering-waves/characters/xiangli-yao_card.webp"),
            ],
        ),
    ]


# ===========================================================================
# C001 — CARTETHYIA / FLEURDELYS
# ===========================================================================
def c001_h01_curved_thorn_laurel_crown() -> mf.Manifold:
    """Curved Gothic thorn-laurel crown with braided C^2 briar ribs, 14 faceted thorns, and central cathedral fleur spire."""
    half_w = 76.0
    xs = np.linspace(-half_w, half_w, 17)
    ys1 = 11.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw1 = 4.6 - 1.3 * np.abs(xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys1 - hw1]), np.column_stack([xs, ys1 + hw1]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=5.2, z_rim_out=5.4, z_floor=3.8),
        n_s=96, n_u=24, z_base=-1.0, name="cart_crown_band",
    )
    # Upper intertwined Gothic briar arch (Right -> mirrored L/R)
    xr = np.array([8.0, 20.0, 35.0, 50.0, 64.0, 73.0])
    yr = np.array([29.0, 32.0, 26.0, 18.0, 9.0, 2.5])
    hwr = np.array([3.2, 2.9, 2.7, 2.5, 2.2, 1.9])
    arch_r = build_sculpted_ribbon_mm(
        np.column_stack([xr, yr - hwr]), np.column_stack([xr, yr + hwr]),
        prof_baroque_keel(z_foot=1.8, z_peak_fn=5.8, sharpness=0.68),
        n_s=64, n_u=22, z_base=-1.0, name="cart_arch_r",
    )
    r_parts = [arch_r]
    # Struts, swept laurel leaves & razor-sharp faceted briar thorns!
    leaf_u = build_laurel_leaf_blade(length_mm=21.0, width_mm=9.0, z_peak=5.4)
    for idx, (tx, ty_lo, ty_hi) in enumerate([(17.0, 10.2, 31.2), (31.0, 8.8, 27.5), (46.0, 6.4, 20.2), (60.0, 3.6, 11.5)]):
        r_parts.append(_beveled_bar_2d((tx, ty_lo), (tx - 3.2, ty_hi), width=3.8, z_thick=4.8, bevel=0.7))
        r_parts.append(_beveled_bar_2d((tx, ty_lo), (tx + 4.8, ty_hi - 4.5), width=3.4, z_thick=4.5, bevel=0.65))
        # Sharp curved Gothic thorn pointing up-outward
        thorn = _faceted_radial_spike(0.0, 14.5 - 1.2 * idx, 68.0 - 8.0 * idx, base_half_w=3.2, z_thick=4.8, z_peak=6.0).translate([tx, ty_hi - 1.5, 0.0])
        r_parts.append(thorn)
        # Swept laurel leaf tucked along lower rim
        r_parts.append(leaf_u.scale([0.92 - 0.10 * idx, 0.92 - 0.10 * idx, 1.0]).rotate([0.0, 0.0, -56.0 - 6.0 * idx]).translate([tx - 2.0, ty_lo + 2.0, 0.0]))
        r_parts.append(make_domed_bead_mm(tx - 1.5, ty_hi + 0.5, 2.5, 2.5, z_base=0.0, z_foot=2.4, z_peak=6.0, n_ang=20, n_rad=8))
    # Towering central cathedral fleur-spire + faceted sapphire-diamond jewel!
    spire = make_orthogonal_4pt_star_mm(0.0, 34.0, rx_arm=15.0, ry_top=24.0, ry_bot=24.0, vx_val=5.0, vy_val=6.0, z_base=-1.0, z_skirt=2.2, z_valley=4.8, z_apex=8.2)
    bez = make_beveled_diamond_bezel_mm(0.0, 22.0, 8.8, 12.2, 6.2, 8.8, 3.5, 5.2, z_base=-1.0, z_skirt=2.4, z_ridge=6.8, z_groove=4.2)
    gem = make_faceted_diamond_gem_mm(0.0, 22.0, 3.4, 5.0, z_base=2.2, z_girdle=5.4, z_apex=8.4)
    # Flanking cathedral lancet horns at center
    horn_L = np.array([[4.5, 11.0], [11.5, 26.0], [14.5, 42.0], [8.5, 50.0]])
    horn_R = np.array([[9.2, 10.5], [16.5, 25.0], [18.2, 41.5], [9.8, 50.5]])
    c_horns = mirror_x_union(build_sculpted_ribbon_mm(horn_L, horn_R, prof_acanthus_blade(1.8, 1.8, lambda s: 6.4 * (1.0 - 0.30 * s), 0.45), n_s=48, n_u=20, z_base=-1.0, name="cart_horn"))
    flat = clip_flat_back_mm(union_all([band, mirror_x_union(union_all(r_parts)), spire, bez, gem, c_horns]))
    bridges = [
        (0.0, 11.0, 10.4, 2.6, 8.8, "y"),
        (-48.0, 5.8, 10.4, 2.6, 8.8, "y"),
        (48.0, 5.8, 10.4, 2.6, 8.8, "y"),
    ]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=81.0, r_vert=134.0, bridges=bridges, max_edge_mm=2.1)


def c001_h02_curved_gothic_gauntlet_cuff() -> mf.Manifold:
    """Curved Fleurdelys gothic hand-armor / forearm gauntlet cuff plate with fluted lancet scrolls & dual strap bridges."""
    hw, hh = 56.0, 44.0
    outer = _sym_poly_from_right([
        (0.0, hh + 12.0), (14.0, hh + 2.0), (36.0, hh - 6.0), (hw, 14.0),
        (hw - 4.0, -18.0), (38.0, -hh + 4.0), (15.0, -hh - 2.0), (0.0, -hh - 8.0),
    ])
    plate = _beveled_slab_from_poly(outer, bevel_in=4.2, z_lip=2.2, z_top=6.2, recess_in=8.0, z_recess=4.0, name="cart_cuff_base")
    # Sweeping baroque filigree scroll ribs curving across gauntlet flanks (high relief for dramatic studio lighting!)
    sL = np.array([[6.0, -34.0], [22.0, -24.0], [38.0, -2.0], [34.0, 24.0], [12.0, 40.0]])
    sR = np.array([[11.0, -38.5], [30.0, -26.5], [46.0, -1.0], [41.0, 27.5], [15.5, 44.5]])
    scrolls = mirror_x_union(build_sculpted_ribbon_mm(sL, sR, prof_baroque_keel(3.2, 9.2, sharpness=0.66), n_s=64, n_u=22, z_base=0.0, name="cart_cuff_scr"))
    # Central gothic spine ridge + diamond jewel bezel
    sp_L = np.array([[0.0, 52.0], [-4.8, 20.0], [-5.2, -16.0], [0.0, -48.0]])
    spine = build_sculpted_ribbon_mm(sp_L, mirror_x(sp_L), prof_baroque_keel(2.6, 8.2, sharpness=0.72), n_s=52, n_u=20, z_base=0.0, name="cart_cuff_sp")
    bez = make_beveled_diamond_bezel_mm(0.0, 4.0, 11.5, 16.5, 8.2, 12.2, 4.8, 7.2, z_base=0.0, z_skirt=3.4, z_ridge=8.4, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.6, 7.0, z_base=3.0, z_girdle=6.4, z_apex=9.8)
    # 4 corner gothic rivets + lancet cutout windows on flanks
    rivs = mirror_x_union(
        make_domed_bead_mm(46.0, 8.0, 2.6, 2.6, z_base=1.0, z_foot=5.2, z_peak=7.6, n_ang=20, n_rad=7)
        + make_domed_bead_mm(42.0, -14.0, 2.6, 2.6, z_base=1.0, z_foot=5.2, z_peak=7.6, n_ang=20, n_rad=7)
    )
    win_r = _beveled_polygon_prism(np.array([[18.0, -6.0], [28.0, 6.0], [24.0, 20.0], [16.0, 8.0]], dtype=np.float64), z_thick=12.0, bevel=0.5, z_base=-2.0)
    flat = clip_flat_back_mm((union_all([plate, scrolls, spine, bez, gem, rivs])) - mirror_x_union(win_r))
    bridges = [
        (-42.0, 0.0, 16.0, 3.2, 9.6, "x"),
        (42.0, 0.0, 16.0, 3.2, 9.6, "x"),
    ]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=44.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c001_h03_pierced_baroque_fleur_cross() -> mf.Manifold:
    """Pierced baroque Cartethyia chest fleur-de-lis cross with continuous C^2 filigree loops & faceted crystal core."""
    parts = []
    # Open diamond gothic frame tying the 4 cross arms
    d_out = np.array([[0.0, 28.0], [-24.0, 0.0], [0.0, -28.0], [24.0, 0.0]], dtype=np.float64)
    parts.append(_open_beveled_frame_from_poly(d_out, frame_w=4.6, z_lip=2.2, z_ridge=6.8, name="cart_cross_fr"))
    # Sharp 4-arm gothic fleur cross foundation
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, rx_arm=36.0, ry_top=40.0, ry_bot=50.0, vx_val=9.2, vy_val=9.8, z_base=-1.5, z_skirt=2.4, z_valley=5.4, z_apex=9.2))
    # 4 ornate fleur-de-lis scrollwork pairs flanking N/S/E/W arms (perpendicular centerline rails -> zero twist!)
    fl_L, fl_R = _ribbon_lr_from_centerline(
        [(3.8, 12.2), (14.0, 18.8), (20.2, 30.2), (12.8, 35.6), (7.5, 30.2)],
        [2.2, 2.4, 2.2, 1.8, 1.2],
        n_out=22,
    )
    top_fleur = mirror_x_union(build_sculpted_ribbon_mm(fl_L, fl_R, prof_baroque_keel(2.0, 7.6, sharpness=0.58), n_s=52, n_u=22, z_base=-1.4, name="cart_fl_t"))
    bot_fleur = top_fleur.mirror([0.0, 1.0, 0.0]).translate([0.0, -6.0, 0.0])
    side_fleur = top_fleur.scale([0.82, 0.82, 0.95]).rotate([0.0, 0.0, 90.0])
    side_fleur2 = side_fleur.mirror([1.0, 0.0, 0.0])
    parts.extend([top_fleur, bot_fleur, side_fleur, side_fleur2])
    # Central deep V-groove bezel + tall faceted Rinascita gem + 4 cardinal pearls
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 12.2, 15.0, 8.8, 11.2, 5.2, 6.8, z_base=-1.4, z_skirt=3.0, z_ridge=9.6, z_groove=5.0))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 6.6, z_base=3.2, z_girdle=6.8, z_apex=11.4))
    for bx, by in [(0.0, 28.0), (0.0, -32.0), (-25.0, 0.0), (25.0, 0.0)]:
        parts.append(make_domed_bead_mm(bx, by, 3.2, 3.2, z_base=-1.0, z_foot=3.2, z_peak=7.8, n_ang=24, n_rad=8))
    m = clip_flat_back_mm(union_all(parts))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-12.0, 0.0), (12.0, 0.0)])


def c001_p01_waist_filigree_clasp() -> mf.Manifold:
    p_in, p_out = _circle_ring_pts(10.0, 15.5, n=56, ry_scale=0.72)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(1.8, 5.8, sharpness=0.55), n_u=22, z_base=-1.0)
    core = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 9.5, 9.5, 6.8, 5.5, 4.0, z_base=-1.0, z_skirt=2.2, z_ridge=6.2, z_groove=3.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 3.8, z_base=2.4, z_girdle=4.8, z_apex=7.4)
    w_r = _make_faceted_petal_ribbon(13.0, 0.0, 14.0, 9.0, 0.0, z_foot=1.6, z_peak=5.4)
    m = clip_flat_back_mm(ring + core + gem + mirror_x_union(w_r))
    return apply_standard_mount(m, "magnet_stitch", 52.0, 26.0)


def c001_p02_boot_spur() -> mf.Manifold:
    """Curved Gothic boot-heel spur collar with faceted 4-pt rowel star."""
    xs = np.linspace(-42.0, 42.0, 15)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, np.full_like(xs, -5.0)]), np.column_stack([xs, np.full_like(xs, 5.0)]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=4.6, z_rim_out=4.6, z_floor=3.4),
        n_s=56, n_u=18, z_base=-0.8, name="spur_band",
    )
    rowel = make_radial_star_mm(0.0, 13.0, 6, 12.0, 8.5, 4.6, z_base=-0.8, z_skirt=2.0, z_valley=4.0, z_apex=6.6)
    neck = _beveled_bar_2d((0.0, 2.0), (0.0, 13.0), width=5.4, z_thick=4.8, bevel=0.8)
    flat = clip_flat_back_mm(band + rowel + neck)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=34.0, r_vert=None, bridges=[(-28.0, 0.0, 10.4, 2.6, 8.4, "x"), (28.0, 0.0, 10.4, 2.6, 8.4, "x")], max_edge_mm=2.0)


def c001_p03_corset_eyelet() -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    o_hex = np.column_stack([11.0 * np.cos(ang), 11.0 * np.sin(ang)])
    i_hex = np.column_stack([4.8 * np.cos(ang), 4.8 * np.sin(ang)])
    fr = make_beveled_frame_ring(o_hex, 0.5 * (o_hex + i_hex), i_hex, z_base=0.0, z_outer_lip=1.8, z_ridge=4.8, z_inner_lip=1.8)
    beads = union_all([make_domed_bead_mm(8.0 * math.cos(a), 8.0 * math.sin(a), 1.6, 1.6, z_base=1.0, z_foot=4.2, z_peak=5.6, n_ang=16, n_rad=6) for a in ang])
    return clip_flat_back(fr + beads, z_min=0.0)


def c001_h04_curved_baroque_shoulder_arch() -> mf.Manifold:
    """Curved Cartethyia/Fleurdelys baroque collarbone & shoulder wing-scroll trim arch with pierced fleur frame."""
    xs = np.linspace(-46.0, 46.0, 15)
    ys = 8.0 * np.cos(0.5 * math.pi * xs / 46.0)
    rail = build_sculpted_ribbon_mm(np.column_stack([xs, ys - 4.4]), np.column_stack([xs, ys + 4.4]), prof_concave_fluted_band(1.8, 5.4, 5.6, 4.0), n_s=68, n_u=22, z_base=-1.0)
    wL = np.array([[6.0, 10.0], [20.0, 22.0], [36.0, 20.0], [44.0, 6.0]])
    wR = np.array([[8.0, 14.5], [22.0, 27.5], [40.0, 24.5], [47.0, 8.5]])
    wing = mirror_x_union(
        build_sculpted_ribbon_mm(wL, wR, prof_acanthus_blade(1.8, 1.8, lambda s: 6.8 * (1.0 - 0.28 * s), 0.44), n_s=52, n_u=20, z_base=-1.0)
        + _beveled_bar_2d((22.0, 6.0), (22.0, 23.0), width=3.8, z_thick=5.0, bevel=0.7)
    )
    bez = make_beveled_diamond_bezel_mm(0.0, 14.0, 11.2, 15.0, 8.0, 11.0, 4.6, 6.4, z_base=-1.0, z_skirt=2.6, z_ridge=8.2, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 4.4, 6.2, z_base=2.4, z_girdle=6.2, z_apex=9.8)
    flat = clip_flat_back_mm(rail + wing + bez + gem)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=76.0, r_vert=128.0, bridges=[(-32.0, 4.0, 12.0, 2.8, 8.8, "y"), (32.0, 4.0, 12.0, 2.8, 8.8, "y")], max_edge_mm=2.0)


def c001_p04_gothic_waist_buckle() -> mf.Manifold:
    b = motif_belt_buckle_frame(w_mm=56.0, h_mm=40.0, style="hex", z_top=6.2)
    bar = _beveled_bar_2d((0.0, -18.0), (0.0, 18.0), width=5.6, z_thick=5.8, bevel=0.9)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.6, z_base=2.0, z_girdle=5.6, z_apex=8.2)
    rivs = union_all([
        make_domed_bead_mm(sx * 21.5, sy * 14.5, 2.2, 2.2, z_base=2.5, z_foot=5.4, z_peak=7.4, n_ang=18, n_rad=6)
        for sx in (-1, 1) for sy in (-1, 1)
    ])
    return clip_flat_back(b + bar + gem + rivs, z_min=0.0)


def c001_p05_curved_boot_cuff_trim() -> mf.Manifold:
    """Curved gothic cathedral-arch boot-cuff front armor applique with central diamond jewel & underside strap bridge."""
    outer = _sym_poly_from_right([(0.0, 26.0), (18.0, 18.0), (36.0, 4.0), (34.0, -16.0), (0.0, -22.0)])
    plate = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.4, z_recess=3.8)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.0, 10.0, z_base=2.0, z_girdle=5.8, z_apex=8.8)
    flat = clip_flat_back_mm(plate + gem)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=44.0, r_vert=None, bridges=[(-24.0, -4.0, 14.0, 2.8, 9.0, "x"), (24.0, -4.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


# ===========================================================================
# C002 — THE SHOREKEEPER
# ===========================================================================
def c002_h01_curved_butterfly_veil_crown() -> mf.Manifold:
    """Curved astral butterfly-crystal veil crown with pierced morpho wing pairs & central faceted crystal spire."""
    half_w = 74.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 4.2 - 1.2 * np.abs(xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(z_foot=1.8, z_rim_in=4.8, z_rim_out=5.0, z_floor=3.6),
        n_s=92, n_u=22, z_base=-1.0, name="sk_band",
    )
    # Pierced morpho-butterfly upper & lower wing frames (Right side -> mirrored L/R!)
    uw_o = np.array([[6.0, 12.0], [18.0, 34.0], [40.0, 44.0], [49.0, 32.0], [32.0, 16.0], [10.0, 8.0]], dtype=np.float64)
    uw_fr = _open_beveled_frame_from_poly(uw_o, frame_w=4.2, z_lip=2.0, z_ridge=6.0, name="sk_uwing")
    lw_o = np.array([[10.0, 8.0], [32.0, 16.0], [60.0, 18.0], [68.0, 8.0], [48.0, 2.0], [22.0, 5.0]], dtype=np.float64)
    lw_fr = _open_beveled_frame_from_poly(lw_o, frame_w=3.8, z_lip=1.8, z_ridge=5.4, name="sk_lwing")
    # Internal butterfly vein struts + astral jewel dots
    v1 = _beveled_bar_2d((12.0, 11.0), (40.0, 36.0), width=2.8, z_thick=5.0, bevel=0.55)
    v2 = _beveled_bar_2d((16.0, 10.0), (57.0, 12.0), width=2.6, z_thick=4.6, bevel=0.5)
    w_gem = make_faceted_diamond_gem_mm(32.0, 29.0, 4.0, 6.2, z_base=0.0, z_girdle=4.6, z_apex=7.4, rot_deg=-24.0)
    w_pearls = union_all([
        make_domed_bead_mm(px, py, 2.4, 2.4, z_base=0.0, z_foot=2.4, z_peak=5.8, n_ang=20, n_rad=7)
        for px, py in [(40.0, 43.0), (48.0, 32.0), (60.0, 17.5)]
    ])
    wings = mirror_x_union(uw_fr + lw_fr + v1 + v2 + w_gem + w_pearls)
    # Central tall faceted crystal prism spire + star cradle
    spire = make_faceted_diamond_gem_mm(0.0, 28.0, 7.6, 22.0, z_base=-1.0, z_girdle=5.2, z_apex=9.2)
    star = make_orthogonal_4pt_star_mm(0.0, 14.0, rx_arm=11.0, ry_top=14.0, ry_bot=10.0, vx_val=3.8, vy_val=3.8, z_base=-1.0, z_skirt=2.4, z_valley=4.8, z_apex=8.2)
    flat = clip_flat_back_mm(band + wings + spire + star)
    bridges = [(0.0, 9.0, 10.4, 2.6, 8.6, "y"), (-46.0, 5.2, 10.4, 2.6, 8.6, "y"), (46.0, 5.2, 10.4, 2.6, 8.6, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=80.5, r_vert=132.0, bridges=bridges, max_edge_mm=2.1)


def c002_h02_geometric_diamond_collar_torque() -> mf.Manifold:
    """Curved Shorekeeper geometric diamond collar torque clasp with open double-chevron lattice & crystal core."""
    xs = np.linspace(-58.0, 58.0, 15)
    y_up = 12.0 - 0.16 * np.abs(xs)
    y_lo = -10.0 - 0.12 * np.abs(xs)
    r_up = build_sculpted_ribbon_mm(np.column_stack([xs, y_up - 2.6]), np.column_stack([xs, y_up + 2.6]), prof_baroque_keel(1.8, 5.6, sharpness=0.65), n_s=72, n_u=20, z_base=-1.0)
    r_lo = build_sculpted_ribbon_mm(np.column_stack([xs, y_lo - 2.4]), np.column_stack([xs, y_lo + 2.4]), prof_baroque_keel(1.8, 5.4, sharpness=0.65), n_s=72, n_u=20, z_base=-1.0)
    # Lattice chevron struts + side 4-point astral stars
    r_side = [
        _beveled_bar_2d((16.0, 9.0), (26.0, -12.0), width=3.4, z_thick=4.8, bevel=0.6),
        _beveled_bar_2d((26.0, -12.0), (42.0, 5.0), width=3.4, z_thick=4.8, bevel=0.6),
        _beveled_bar_2d((42.0, 5.0), (54.0, -16.0), width=3.4, z_thick=4.8, bevel=0.6),
        make_orthogonal_4pt_star_mm(34.0, -2.0, 9.5, 11.5, 11.5, 3.2, 3.2, z_base=-1.0, z_skirt=2.0, z_valley=4.4, z_apex=7.4),
    ]
    # Center cascading faceted diamond crystal + outer bezel
    c_bez = make_beveled_diamond_bezel_mm(0.0, -2.0, 15.0, 21.0, 11.2, 16.0, 6.8, 10.0, z_base=-1.0, z_skirt=2.6, z_ridge=7.6, z_groove=4.2)
    c_gem = make_faceted_diamond_gem_mm(0.0, -2.0, 6.5, 9.6, z_base=2.2, z_girdle=5.6, z_apex=9.6)
    drop = make_faceted_diamond_gem_mm(0.0, -26.0, 4.6, 8.8, z_base=-1.0, z_girdle=4.0, z_apex=6.8)
    flat = clip_flat_back_mm(r_up + r_lo + mirror_x_union(union_all(r_side)) + c_bez + c_gem + drop)
    bridges = [(-44.0, -4.0, 12.0, 2.8, 9.6, "x"), (44.0, -4.0, 12.0, 2.8, 9.6, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=72.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c002_h03_faceted_star_waist_brooch() -> mf.Manifold:
    """Faceted Shorekeeper 4-point astral star waist brooch inside pierced diamond orbit frame + swept butterfly tails."""
    parts = []
    # Outer pierced beveled diamond orbit ring
    d_out = np.array([[0.0, 34.0], [-29.0, 0.0], [0.0, -34.0], [29.0, 0.0]], dtype=np.float64)
    parts.append(_open_beveled_frame_from_poly(d_out, frame_w=4.4, z_lip=2.0, z_ridge=6.6, name="sk_brooch_orb"))
    # Swept butterfly-wing lower tails curving downward
    tL = np.array([[4.0, -24.0], [18.0, -32.0], [28.0, -46.0], [18.0, -54.0]])
    tR = np.array([[8.0, -20.0], [24.0, -28.0], [34.0, -45.0], [20.5, -55.0]])
    parts.append(mirror_x_union(build_sculpted_ribbon_mm(tL, tR, prof_acanthus_blade(1.8, 1.8, lambda s: 6.8 * (1.0 - 0.35 * s), 0.48), n_s=52, n_u=22, z_base=-1.4, name="sk_tail")))
    # Razor-sharp 4-point primary star + secondary 45-deg diagonal rays
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, rx_arm=36.0, ry_top=38.0, ry_bot=42.0, vx_val=8.8, vy_val=8.8, z_base=-1.5, z_skirt=2.4, z_valley=5.6, z_apex=10.6))
    parts.append(make_orthogonal_4pt_star_mm(0.0, 0.0, rx_arm=22.0, ry_top=22.0, ry_bot=22.0, vx_val=6.2, vy_val=6.2, z_base=-1.4, z_skirt=2.2, z_valley=4.6, z_apex=8.0, rot_deg=45.0))
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 11.4, 13.8, 8.2, 10.2, 4.8, 6.2, z_base=-1.2, z_skirt=3.2, z_ridge=9.8, z_groove=5.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 6.0, z_base=3.4, z_girdle=7.0, z_apex=11.8))
    m = clip_flat_back_mm(union_all(parts))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, -18.0)])


def c002_p01_star_stud() -> mf.Manifold:
    st = make_orthogonal_4pt_star_mm(0.0, 0.0, 12.5, 14.5, 14.5, 4.2, 4.2, z_base=0.0, z_skirt=2.0, z_valley=3.8, z_apex=6.4)
    p_in, p_out = _circle_ring_pts(5.8, 8.2, n=36)
    rg = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(1.6, 4.6, sharpness=0.5), n_u=16, z_base=0.0)
    m = clip_flat_back_mm(st + rg)
    return apply_standard_mount(m, "stitch", 25.0, 29.0)


def c002_p02_ankle_ring() -> mf.Manifold:
    band = motif_ring_or_bangle(inner_dia_mm=72.0, height_mm=10.5, wall_mm=3.2, open_gap_mm=18.0, claw_tip=False)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 9.5, 7.5, 7.5, 3.2, 2.8, z_base=0.0, z_skirt=1.8, z_valley=3.4, z_apex=5.6).rotate([90.0, 0.0, 0.0]).translate([0.0, 39.2, 5.25])
    return clip_flat_back(band + star, z_min=0.0)


def c002_p03_ribbon_drop() -> mf.Manifold:
    drop = make_faceted_diamond_gem_mm(0.0, -4.0, 8.6, 20.0, z_base=0.0, z_girdle=3.4, z_apex=6.2)
    w_r = _make_faceted_petal_ribbon(0.8, 4.0, 13.5, 7.0, 26.0, z_foot=1.6, z_peak=4.8, z_base=0.0)
    eye = make_jump_ring_eyelet(0.0, 17.0, outer_r=3.8, hole_r=1.7, z_base=0.0, z_top=3.4)
    gus = _chamfered_box(4.4, 5.0, 3.4, bevel=0.5, cx=0.0, cy=14.0, z0=0.0)
    return clip_flat_back(drop + mirror_x_union(w_r) + gus + eye, z_min=0.0)


def c002_h04_curved_astral_veil_comb() -> mf.Manifold:
    """Curved Shorekeeper back-of-head astral butterfly & twin-star veil anchor crest."""
    xs = np.linspace(-48.0, 48.0, 15)
    ys = 6.0 * np.cos(0.5 * math.pi * xs / 48.0)
    base = build_sculpted_ribbon_mm(np.column_stack([xs, ys - 4.0]), np.column_stack([xs, ys + 4.0]), prof_concave_fluted_band(1.8, 5.2, 5.4, 3.8), n_s=64, n_u=20, z_base=-1.0)
    w_o = np.array([[4.0, 8.0], [16.0, 28.0], [38.0, 22.0], [42.0, 4.0], [12.0, 4.0]], dtype=np.float64)
    w_fr = mirror_x_union(_open_beveled_frame_from_poly(w_o, frame_w=4.0, z_lip=1.8, z_ridge=5.8) + make_orthogonal_4pt_star_mm(24.0, 15.0, 8.0, 9.5, 9.5, 2.8, 2.8, z_base=-0.8, z_skirt=2.0, z_valley=4.4, z_apex=7.2))
    core = make_faceted_diamond_gem_mm(0.0, 16.0, 6.8, 15.0, z_base=-1.0, z_girdle=5.2, z_apex=8.8)
    flat = clip_flat_back_mm(base + w_fr + core)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=80.0, r_vert=132.0, bridges=[(-30.0, 4.0, 10.4, 2.6, 8.6, "y"), (30.0, 4.0, 10.4, 2.6, 8.6, "y")], max_edge_mm=2.0)


def c002_p04_diamond_mantle_clasp() -> mf.Manifold:
    d_o = np.array([[0.0, 18.0], [-25.0, 0.0], [0.0, -18.0], [25.0, 0.0]], dtype=np.float64)
    fr = _open_beveled_frame_from_poly(d_o, frame_w=4.6, z_lip=1.8, z_ridge=5.8)
    st = make_orthogonal_4pt_star_mm(0.0, 0.0, 23.0, 16.5, 16.5, 5.2, 5.2, z_base=0.0, z_skirt=2.2, z_valley=4.6, z_apex=7.4)
    return apply_standard_mount(clip_flat_back_mm(fr + st), "magnet_stitch", 50.0, 36.0)


def c002_p05_curved_ribbon_cuff() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 24.0), (20.0, 18.0), (38.0, 6.0), (36.0, -14.0), (16.0, -22.0), (0.0, -24.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.6, z_recess=3.8)
    st = make_orthogonal_4pt_star_mm(0.0, 0.0, 18.0, 18.0, 18.0, 5.4, 5.4, z_base=1.5, z_skirt=4.0, z_valley=6.0, z_apex=9.0)
    return _curved_wrap_with_clean_bridges(pl + st, r_horiz=42.0, r_vert=None, bridges=[(-26.0, 0.0, 14.0, 2.8, 9.0, "x"), (26.0, 0.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


def c002_p06_curved_back_sash_plate() -> mf.Manifold:
    """Curved Shorekeeper lower-back crystalline butterfly-veil sash anchor plate with dual elastic bridges."""
    outer = _sym_poly_from_right([(0.0, 32.0), (26.0, 24.0), (44.0, 8.0), (42.0, -18.0), (20.0, -28.0), (0.0, -32.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=4.0, z_lip=2.2, z_top=6.2, recess_in=7.6, z_recess=4.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 19.0, 10.0, 13.8, 5.8, 8.2, z_base=1.5, z_skirt=4.0, z_ridge=8.6, z_groove=5.2)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 8.0, z_base=3.8, z_girdle=7.0, z_apex=10.6)
    return _curved_wrap_with_clean_bridges(pl + bez + gem, r_horiz=96.0, r_vert=None, bridges=[(-30.0, 0.0, 18.0, 3.2, 9.4, "x"), (30.0, 0.0, 18.0, 3.2, 9.4, "x")], max_edge_mm=2.0)


# ===========================================================================
# C003 — ZANI (Flagged: Curved Demon Horns)
# ===========================================================================
def c003_h01_faceted_tie_spear() -> mf.Manifold:
    """Sharp architectural Montelli cravat spear & faceted tie-bar with dual fuller blades & center Montelli diamond crest."""
    # Elongated vertical tie spear blade (Y = -58 .. +46 mm)
    sp_L = np.array([[0.0, -58.0], [-7.5, -30.0], [-10.5, 4.0], [-8.0, 32.0], [0.0, 46.0]])
    blade = build_sculpted_ribbon_mm(sp_L, mirror_x(sp_L), prof_baroque_keel(2.0, 8.8, sharpness=0.78), n_s=96, n_u=28, z_base=-1.4, min_tip_w_mm=1.8, name="zani_spear")
    # Horizontal architectural tie-bar crossguard wings (X = -32 .. +32 mm)
    bar_pts = np.array([[-32.0, 6.0], [32.0, 6.0], [28.0, 17.5], [-28.0, 17.5]], dtype=np.float64)
    bar = _beveled_polygon_prism(bar_pts, z_thick=7.4, bevel=1.4, z_base=0.0, name="zani_tbar")
    # Recessed tactical grooves + side hex bolts on tie-bar
    g_r = _chamfered_box(13.0, 2.8, 2.0, bevel=0.4, cx=19.0, cy=11.8, z0=5.8)
    bolts = mirror_x_union(_hex_bolt_boss(25.0, 11.8, 2.1, 4.5, 8.0))
    # Central beveled Montelli diamond bezel & proud faceted obsidian-gold gem
    bez = make_beveled_diamond_bezel_mm(0.0, 11.8, 10.8, 13.8, 7.6, 9.8, 4.4, 5.8, z_base=0.0, z_skirt=3.2, z_ridge=9.6, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 11.8, 4.2, 5.6, z_base=3.4, z_girdle=7.0, z_apex=11.2)
    # Stepped spear collar chevrons
    c1 = _beveled_polygon_prism(np.array([[0.0, -16.0], [14.0, -6.0], [10.0, -1.0], [0.0, -8.5], [-10.0, -1.0], [-14.0, -6.0]]), z_thick=7.8, bevel=1.0, z_base=0.0)
    m = clip_flat_back_mm(((blade + bar + c1) - mirror_x_union(g_r)) + bolts + bez + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 11.8), brooch_len=34.0, brooch_axis="x", magnets_xy=[(0.0, -18.0, 8.2)], stitches_xy=[(0.0, -34.0)])


def c003_h02_montelli_shield_belt_clasp() -> mf.Manifold:
    """Heavy beveled Montelli shield-crest belt clasp with sunken enamel bay, raised winged-M crest & webbing slots."""
    base = make_chamfered_faction_badge(w_mm=68.0, h_mm=66.0, shape="shield", z_thick=7.8, recess_depth=2.4, emblem_style="blank", mount="none")
    # Flanking beveled leather-belt strap frames integrated monolithically on L & R!
    loop_r = _chamfered_box(16.0, 44.0, 7.2, bevel=1.2, cx=37.0, cy=2.0, z0=0.0)
    slot_r = _beveled_slot_cutter(6.2, 30.0, 0.0, 7.2, flare=0.85, cx=39.5, cy=2.0)
    flanks = mirror_x_union(loop_r - slot_r)
    # Raised bespoke Montelli heraldic winged-diamond chevron emblem inside sunken bay (z_floor = 5.4)
    wL = np.array([[0.0, -18.0], [9.5, -2.0], [21.0, 14.0], [14.0, 20.0], [4.0, 4.0]])
    wR = np.array([[0.0, -10.0], [6.0, 1.0], [15.0, 15.0], [11.0, 19.0], [2.0, 8.0]])
    wings = mirror_x_union(build_sculpted_ribbon_mm(wL, wR, prof_baroque_keel(4.6, 9.0, sharpness=0.68), n_s=48, n_u=20, z_base=3.0, name="zani_mw"))
    center_gem = make_faceted_diamond_gem_mm(0.0, 4.0, 7.4, 11.5, z_base=3.8, z_girdle=7.6, z_apex=10.6)
    bolts = mirror_x_union(_hex_bolt_boss(26.0, 22.0, 2.3, 4.5, 8.4) + _hex_bolt_boss(22.0, -14.0, 2.3, 4.5, 8.4))
    m = clip_flat_back_mm(base + flanks + wings + center_gem + bolts)
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -18.0)])


def c003_h03_curved_armored_knuckle_plate() -> mf.Manifold:
    """Curved Zani armored knuckle / cufflink carapace plate with 3 angled tactical bevel chevrons & dual elastic bridges."""
    hw, hh = 50.0, 34.0
    outer = _sym_poly_from_right([
        (0.0, hh + 6.0), (24.0, hh), (hw, 14.0), (hw - 3.0, -14.0), (26.0, -hh), (0.0, -hh - 4.0),
    ])
    shell = _beveled_polygon_prism(outer, z_thick=6.4, bevel=1.8, z_base=0.0, center_peak_add=0.8, name="zani_knk")
    # 3 crisp raised tactical armor chevrons across knuckle dorsum (build123d true chamfer -> 0 SI after dome wrap!)
    chevs = []
    for cy in (-14.0, 0.0, 14.0):
        cp = np.array([[0.0, cy + 7.5], [30.0, cy + 1.5], [28.0, cy - 3.5], [0.0, cy + 2.5], [-28.0, cy - 3.5], [-30.0, cy + 1.5]], dtype=np.float64)
        chevs.append(_bd_beveled_poly(cp, z_thick=2.6, bevel=0.65, z_base=5.2, name="zani_ch"))
    # 4 recessed socket-head hex bolts & center faceted brass stud
    bolts = mirror_x_union(_hex_bolt_boss(36.0, 12.0, 2.4, 3.0, 7.2) + _hex_bolt_boss(36.0, -12.0, 2.4, 3.0, 7.2))
    stud = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 7.8, z_base=4.0, z_girdle=7.8, z_apex=10.2)
    flat = clip_flat_back_mm(union_all([shell, bolts, stud] + chevs))
    bridges = [(-36.0, 0.0, 15.0, 3.0, 9.4, "x"), (36.0, 0.0, 15.0, 3.0, 9.4, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=42.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c003_p01_waistcoat_buckle() -> mf.Manifold:
    b = motif_belt_buckle_frame(w_mm=34.0, h_mm=44.0, style="rect", z_top=6.6)
    bolts = mirror_x_union(_hex_bolt_boss(14.5, 19.0, 2.0, 4.0, 7.2) + _hex_bolt_boss(14.5, -19.0, 2.0, 4.0, 7.2))
    return clip_flat_back(b + bolts, z_min=0.0)


def c003_p02_collar_tip() -> mf.Manifold:
    return motif_collar_tip_spear(w_mm=28.0, h_mm=36.0, with_clip_slot=True)


def c003_p03_collar_clip() -> mf.Manifold:
    return _build_ergonomic_collar_pinch_clip()


def c003_p04_strap_keeper() -> mf.Manifold:
    return _make_strap_keeper(w_mm=30.0, h_mm=14.0, z_top=6.2, style="tech")


def c003_h04_curved_forearm_wrist_guard() -> mf.Manifold:
    """Curved Zani bold architectural stepped-V Montelli armored knuckle-and-wrist cuff with twin horizontal guard rails."""
    half_w = 64.0
    xs = np.linspace(-half_w, half_w, 17)
    # Top parallel fluted horizontal guard rail spanning wide forearm armor band
    yt = 17.5 + 2.5 * np.cos(0.5 * math.pi * xs / half_w)
    top_rail = build_sculpted_ribbon_mm(
        np.column_stack([xs, yt - 3.4]), np.column_stack([xs, yt + 3.4]),
        prof_concave_fluted_band(2.2, 7.6, 7.8, 5.4), n_s=72, n_u=22, z_base=-1.15, name="zani_h04_tr",
    )
    # Bottom parallel fluted horizontal guard rail stepped downward into bold architectural V
    yb = -14.5 - 4.5 * (1.0 - np.abs(xs) / half_w)
    bot_rail = build_sculpted_ribbon_mm(
        np.column_stack([xs, yb - 3.4]), np.column_stack([xs, yb + 3.4]),
        prof_concave_fluted_band(2.2, 7.6, 7.8, 5.4), n_s=72, n_u=22, z_base=-1.25, name="zani_h04_br",
    )
    # Wide stepped vertical armored end-pillars & angled diagonal truss ribs framing twin open horizontal slots!
    pillars = mirror_x_union(
        _chamfered_box(12.0, 38.0, 8.6, bevel=1.5, cx=59.0, cy=1.5, z0=-1.35)
        + _beveled_bar_2d((28.0, 17.0), (40.0, -15.5), width=5.6, z_thick=7.4, bevel=0.9, z_base=-1.30)
        + _hex_bolt_boss(59.0, 14.0, 2.3, 4.5, 9.4)
        + _hex_bolt_boss(59.0, -11.0, 2.3, 4.5, 9.4)
    )
    # Bold central architectural stepped-V Montelli armored knuckle keystone (proud thick stepped-V!)
    v_outer = _sym_poly_from_right([
        (0.0, 25.0), (17.0, 21.0), (23.0, 5.0), (17.0, -15.0), (0.0, -29.0),
    ])
    v_plate = _beveled_slab_from_poly(v_outer, bevel_in=3.2, z_lip=2.8, z_top=10.0, recess_in=6.2, z_recess=6.8).translate([0.0, 0.0, -0.45])
    # Stepped V-chevron armor ridge + deep V-groove crimson diamond centerpiece
    v_bar = mirror_x_union(_beveled_bar_2d((0.0, -23.0), (16.0, 14.0), width=4.8, z_thick=11.0, bevel=0.9, z_base=-1.10))
    bez = make_beveled_diamond_bezel_mm(0.0, 2.0, 9.8, 14.2, 7.0, 10.2, 4.0, 6.0, z_base=-1.05, z_skirt=6.2, z_ridge=12.0, z_groove=8.0)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 3.8, 5.8, z_base=5.6, z_girdle=9.8, z_apex=13.4)
    flat = clip_flat_back_mm(union_all([top_rail, bot_rail, pillars, v_plate, v_bar, bez, gem]))
    bridges = [(-56.0, 1.5, 16.0, 3.2, 9.6, "x"), (56.0, 1.5, 16.0, 3.2, 9.6, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=68.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c003_p05_coat_epaulette_shield() -> mf.Manifold:
    return make_chamfered_faction_badge(w_mm=62.0, h_mm=48.0, shape="shield", z_thick=6.6, recess_depth=2.0, emblem_style="chevron", mount="brooch_magnet")


# ===========================================================================
# C004 — CARLOTTA
# ===========================================================================
def c004_h01_montelli_crystal_chest_brooch() -> mf.Manifold:
    """Carlotta's dazzling Montelli crystal-cut diamond chest brooch with 8 radiating shards & baroque filigree scrolls."""
    parts = []
    # Outer baroque filigree diamond collar frame
    p_in, p_out = _circle_ring_pts(20.0, 26.0, n=72, ry_scale=1.18)
    parts.append(build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 6.8, 7.0, 4.8), n_u=26, z_base=-1.5))
    # 8 radiating crystal shards (4 long cardinal + 4 angled emerald-cut facets)
    parts.append(make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=40.0, r_outer_odd=30.0, r_valley=15.0, z_base=-1.6, z_skirt=2.4, z_valley=5.6, z_apex=9.8))
    # Swept Venetian filigree scroll wings embracing lower cheeks
    sL = np.array([[6.0, -32.0], [22.0, -28.0], [34.0, -10.0], [28.0, 12.0], [18.0, 18.0]])
    sR = np.array([[10.0, -37.0], [28.0, -32.0], [40.0, -10.0], [33.0, 15.0], [21.0, 21.0]])
    parts.append(mirror_x_union(build_sculpted_ribbon_mm(sL, sR, prof_baroque_keel(1.8, 7.2, sharpness=0.56), n_s=60, n_u=24, z_base=-1.5, name="carl_scr")))
    # Deep V-groove Montelli bezel + towering emerald-cut faceted opal diamond gem!
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 15.6, 20.4, 11.4, 15.2, 7.0, 9.6, z_base=-1.4, z_skirt=3.2, z_ridge=10.2, z_groove=5.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 9.2, z_base=3.4, z_girdle=7.6, z_apex=12.8))
    # 4 cardinal pearled prongs
    for px, py in [(0.0, 22.0), (0.0, -22.0), (-17.0, 0.0), (17.0, 0.0)]:
        parts.append(make_domed_bead_mm(px, py, 3.0, 3.0, z_base=0.0, z_foot=4.2, z_peak=9.0, n_ang=22, n_rad=8))
    m = clip_flat_back_mm(union_all(parts))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-14.0, -10.0), (14.0, -10.0)])


def c004_h02_venetian_filigree_hairpin_crest() -> mf.Manifold:
    """Curved Venetian Renaissance filigree hair crest with scalloped scrollwork arch, 3 pearls & teardrop crown gem."""
    half_w = 54.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 8.0 * np.cos(0.5 * math.pi * xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 4.2]), np.column_stack([xs, ys + 4.2]),
        prof_concave_fluted_band(1.8, 5.2, 5.4, 3.8), n_s=72, n_u=22, z_base=-1.15, name="carl_hc_b",
    )
    # Swept Venetian C^2 baroque filigree scrolls (perpendicular centerline rails -> zero crossing!)
    sc1_L, sc1_R = _ribbon_lr_from_centerline(
        [(8.2, 9.8), (19.2, 24.5), (35.5, 28.0), (44.8, 15.5), (34.8, 4.5)],
        [2.6, 2.8, 2.6, 2.3, 1.8],
        n_out=22,
    )
    scr_r = build_sculpted_ribbon_mm(sc1_L, sc1_R, prof_baroque_keel(1.8, 6.4, sharpness=0.55), n_s=56, n_u=22, z_base=-1.35, name="carl_hc_scr")
    tie_r = _beveled_bar_2d((24.0, 5.5), (26.0, 26.5), width=4.0, z_thick=6.1, bevel=0.65, z_base=-1.25)
    pearl_r = make_domed_bead_mm(26.0, 27.5, 4.0, 4.0, z_base=-1.45, z_foot=2.6, z_peak=7.2, n_ang=24, n_rad=9)
    # Center Venetian teardrop crown gem & scalloped finial (staggered z_base for zero coplanar kissing!)
    td = _bd_beveled_poly(_teardrop_poly(10.5, 16.0, 12.0, n=32), z_thick=6.6, bevel=1.8, z_base=0.0, name="carl_td").translate([0.0, 22.0, 0.0])
    td_ext = td + mf.Manifold.cylinder(2.0, 7.0, 7.0, circular_segments=24).translate([0.0, 20.0, -1.2])
    gem = make_faceted_diamond_gem_mm(0.0, 20.0, 5.4, 8.6, z_base=-0.95, z_girdle=5.8, z_apex=9.2)
    top_p = make_domed_bead_mm(0.0, 38.5, 3.6, 3.6, z_base=-1.05, z_foot=2.4, z_peak=6.6, n_ang=24, n_rad=8)
    flat = clip_flat_back_mm(union_all([band, mirror_x_union(scr_r + tie_r + pearl_r), td_ext, gem, top_p]))
    bridges = [(-28.0, 5.5, 10.4, 2.6, 8.6, "y"), (28.0, 5.5, 10.4, 2.6, 8.6, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=78.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.0)


def c004_h03_baroque_corset_buckle() -> mf.Manifold:
    """Ornate Venetian scalloped-oval baroque corset buckle with pierced scrollwork strap loops & faceted center stone."""
    # Scalloped oval baroque outer ring
    ang = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    r_sc = 1.0 + 0.06 * np.cos(12.0 * ang)
    p_out = np.column_stack([38.0 * r_sc * np.cos(ang), 25.0 * r_sc * np.sin(ang)])
    p_in = np.column_stack([28.5 * np.cos(ang), 16.5 * np.sin(ang)])
    frame = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 7.2, 7.4, 5.0), n_u=26, z_base=-1.4, name="carl_bkl_fr")
    # Center sculpted bridge bar + flanking filigree scroll brackets
    bar = _beveled_bar_2d((0.0, -20.0), (0.0, 20.0), width=11.0, z_thick=6.4, bevel=1.3)
    h_bar = _beveled_bar_2d((-33.0, 0.0), (33.0, 0.0), width=8.2, z_thick=5.8, bevel=1.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 15.0, 8.6, 11.0, 5.0, 6.6, z_base=-1.2, z_skirt=2.8, z_ridge=8.6, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.4, z_base=3.0, z_girdle=6.4, z_apex=10.2)
    beads = union_all([
        make_domed_bead_mm(33.5 * math.cos(a), 21.0 * math.sin(a), 2.3, 2.3, z_base=1.0, z_foot=5.8, z_peak=8.2, n_ang=18, n_rad=7)
        for a in np.linspace(0.0, 2.0 * math.pi, 12, endpoint=False)
    ])
    m = clip_flat_back_mm(frame + bar + h_bar + bez + gem + beads)
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-22.0, 0.0), (22.0, 0.0)])


def c004_p01_pistol_holster_clip() -> mf.Manifold:
    return make_tactical_qr_buckle(webbing_w_mm=20.0, style="hex_clasp", z_thick=7.2, part="frame_onepiece")


def c004_p02_cuff_button() -> mf.Manifold:
    m = motif_rosette_flower_clasp(dia_mm=24.0, n_petals=6, z_top=5.4, mount="stitch")
    return m


def c004_p03_ribbon_finial() -> mf.Manifold:
    m = motif_pendant_drop(w_mm=18.0, h_mm=42.0, style="diamond", z_top=5.6)
    bead = make_domed_bead_mm(0.0, 0.0, 3.6, 5.2, z_base=2.0, z_foot=4.8, z_peak=7.2, n_ang=22, n_rad=7)
    return clip_flat_back(m + bead, z_min=0.0)


def c004_h04_curved_shoulder_capelet_clasp() -> mf.Manifold:
    """Curved Carlotta Venetian scrollwork shoulder capelet clasp with opal diamond center & twin cloak-pin bridges."""
    p_in, p_out = _circle_ring_pts(13.0, 18.0, n=64, ry_scale=1.18)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(1.8, 6.4, 6.6, 4.4), n_u=22, z_base=-1.0)
    sL = np.array([[15.0, 6.0], [28.0, 15.0], [42.0, 10.0], [44.0, -4.0], [32.0, -12.0]])
    sR = np.array([[15.0, -2.0], [27.0, 8.0], [37.0, 6.0], [38.0, -5.0], [26.0, -15.0]])
    scr = mirror_x_union(build_sculpted_ribbon_mm(sL, sR, prof_baroque_keel(1.8, 6.4, sharpness=0.58), n_s=52, n_u=20, z_base=-1.0) + make_domed_bead_mm(34.0, 6.0, 2.8, 2.8, z_base=0.0, z_foot=3.2, z_peak=7.2, n_ang=20, n_rad=7))
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.2, 16.0, 8.8, 11.8, 5.0, 7.0, z_base=-1.0, z_skirt=2.8, z_ridge=8.4, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.8, 6.8, z_base=2.6, z_girdle=6.4, z_apex=10.2)
    flat = clip_flat_back_mm(ring + scr + bez + gem)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=74.0, r_vert=126.0, bridges=[(-28.0, 0.0, 10.4, 2.6, 8.8, "y"), (28.0, 0.0, 10.4, 2.6, 8.8, "y")], max_edge_mm=2.0)


def c004_p04_thigh_garter_buckle() -> mf.Manifold:
    b = motif_belt_buckle_frame(w_mm=48.0, h_mm=36.0, style="diamond", z_top=6.0)
    bar = _beveled_bar_2d((0.0, -15.0), (0.0, 15.0), width=4.6, z_thick=5.6, bevel=0.8)
    p = union_all([make_domed_bead_mm(px, py, 2.2, 2.2, z_base=1.5, z_foot=5.0, z_peak=7.2, n_ang=18, n_rad=6) for px, py in [(0.0, 16.0), (0.0, -16.0), (-21.0, 0.0), (21.0, 0.0)]])
    return clip_flat_back(b + bar + p, z_min=0.0)


def c004_p05_curved_boot_cuff_crest() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 25.0), (18.0, 18.0), (38.0, 6.0), (34.0, -16.0), (0.0, -22.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.4, z_recess=3.8)
    gem = make_faceted_diamond_gem_mm(0.0, 2.0, 6.8, 11.2, z_base=2.0, z_girdle=5.8, z_apex=9.2)
    pearls = mirror_x_union(make_domed_bead_mm(22.0, 4.0, 3.0, 3.0, z_base=2.0, z_foot=5.0, z_peak=7.8, n_ang=20, n_rad=7))
    return _curved_wrap_with_clean_bridges(pl + gem + pearls, r_horiz=44.0, r_vert=None, bridges=[(-24.0, -2.0, 14.0, 2.8, 9.0, "x"), (24.0, -2.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


# ===========================================================================
# C005 — PHOEBE
# ===========================================================================
def c005_h01_curved_stained_glass_hat_crest() -> mf.Manifold:
    """Curved Order-of-the-Deep stained-glass acolyte hat crest with pierced rose-window arch & 8-ray golden crown."""
    half_w = 60.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 6.0 * np.cos(0.5 * math.pi * xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 4.4]), np.column_stack([xs, ys + 4.4]),
        prof_concave_fluted_band(1.8, 5.4, 5.6, 3.8), n_s=84, n_u=22, z_base=-1.1, name="phb_hat_b",
    )
    # Gothic pointed cathedral rose-window arch frame centered at (0, 26)
    arch_o = _sym_poly_from_right([
        (0.0, 56.0), (14.0, 46.0), (24.0, 28.0), (24.0, 6.0), (0.0, 4.0),
    ])
    arch_fr = _open_beveled_frame_from_poly(arch_o, frame_w=4.8, z_lip=2.0, z_ridge=6.4, name="phb_arch")
    # Pierced circular rose-window tracery ring + 6 radial stained-glass mullions inside arch!
    p_in, p_out = _circle_ring_pts(10.5, 14.5, n=56, cy=26.0)
    rose_r = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(1.8, 5.8, sharpness=0.55), n_u=20, z_base=-0.9)
    mullions = [
        _beveled_bar_2d((0.0, 6.0), (0.0, 54.0), width=3.2, z_thick=5.2, bevel=0.6),
        _beveled_bar_2d((-21.0, 26.0), (21.0, 26.0), width=3.0, z_thick=5.0, bevel=0.55),
    ]
    for deg in (45.0, 135.0):
        a = math.radians(deg)
        mullions.append(_beveled_bar_2d((-14.0 * math.cos(a), 26.0 - 14.0 * math.sin(a)), (14.0 * math.cos(a), 26.0 + 14.0 * math.sin(a)), width=2.6, z_thick=4.8, bevel=0.5))
    # Flanking swept gothic side wings hugging hat brim
    wL = np.array([[22.0, 10.0], [38.0, 18.0], [56.0, 10.0], [50.0, 2.0]])
    wR = np.array([[22.0, 16.0], [40.0, 26.0], [60.0, 13.0], [54.0, 5.0]])
    wings = mirror_x_union(build_sculpted_ribbon_mm(wL, wR, prof_acanthus_blade(1.8, 1.8, lambda s: 6.0 * (1.0 - 0.30 * s), 0.45), n_s=48, n_u=20, z_base=-1.25))
    # Center faceted sun-diamond gem + crowning 4-pt star finial
    gem = make_faceted_diamond_gem_mm(0.0, 26.0, 5.6, 7.6, z_base=0.0, z_girdle=5.2, z_apex=8.4)
    top_star = make_orthogonal_4pt_star_mm(0.0, 58.0, 8.5, 11.5, 8.5, 2.8, 2.8, z_base=-0.8, z_skirt=2.0, z_valley=4.6, z_apex=7.4)
    flat = clip_flat_back_mm(union_all([band, arch_fr, rose_r, wings, gem, top_star] + mullions))
    bridges = [(0.0, 6.0, 10.4, 2.6, 8.8, "y"), (-42.0, 3.5, 10.4, 2.6, 8.8, "y"), (42.0, 3.5, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=84.0, r_vert=140.0, bridges=bridges, max_edge_mm=2.1)


def c005_h02_sun_star_chest_brooch() -> mf.Manifold:
    """Phoebe's 8-ray golden sun-star chest brooch nested inside a beaded halo ring with stained-glass diamond bezel."""
    p_in, p_out = _circle_ring_pts(22.0, 28.0, n=80)
    halo = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 7.0, 7.2, 5.0), n_u=26, z_base=-1.5, name="phb_sun_halo")
    star = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=42.0, r_outer_odd=32.0, r_valley=14.5, z_base=-1.6, z_skirt=2.4, z_valley=5.6, z_apex=10.6)
    beads = union_all([
        make_domed_bead_mm(25.0 * math.cos(math.radians(k * 45.0 + 22.5)), 25.0 * math.sin(math.radians(k * 45.0 + 22.5)), 2.8, 2.8, z_base=0.0, z_foot=4.8, z_peak=8.2, n_ang=22, n_rad=8)
        for k in range(8)
    ])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 13.0, 9.4, 9.4, 5.6, 5.6, z_base=-1.2, z_skirt=3.2, z_ridge=10.0, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 5.4, z_base=3.4, z_girdle=7.2, z_apex=12.0)
    m = clip_flat_back_mm(halo + star + beads + bez + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 17.0), (0.0, -17.0)])


def c005_h03_lantern_waist_medallion() -> mf.Manifold:
    """Ornate gothic lantern-motif hip/waist medallion with arched turret cap, pierced stained-glass window & drop finial."""
    # Gothic lantern hex-arch body frame (Y = -28 .. +24)
    cage_o = _sym_poly_from_right([
        (0.0, 32.0), (18.0, 22.0), (22.0, 12.0), (18.0, -20.0), (0.0, -30.0),
    ])
    cage = _open_beveled_frame_from_poly(cage_o, frame_w=4.8, z_lip=2.2, z_ridge=7.2, name="phb_lant_cage")
    # Stepped spire roof cap + top jump bail
    roof_o = _sym_poly_from_right([(0.0, 48.0), (10.0, 34.0), (22.0, 22.0), (0.0, 18.0)])
    roof = _beveled_slab_from_poly(roof_o, bevel_in=2.4, z_lip=2.2, z_top=7.4, name="phb_lant_roof")
    bail = make_jump_ring_eyelet(0.0, 51.0, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.6, bevel=0.8)
    # Inner stained-glass cross mullions + radiant center star-flame gem!
    m_v = _beveled_bar_2d((0.0, -28.0), (0.0, 24.0), width=4.2, z_thick=5.8, bevel=0.75)
    m_h = _beveled_bar_2d((-19.0, 0.0), (19.0, 0.0), width=3.8, z_thick=5.6, bevel=0.7)
    flame = make_orthogonal_4pt_star_mm(0.0, 0.0, 11.5, 16.5, 14.5, 4.2, 4.2, z_base=-1.0, z_skirt=2.6, z_valley=5.8, z_apex=10.2)
    bot_drop = make_faceted_diamond_gem_mm(0.0, -38.0, 5.2, 10.8, z_base=-1.0, z_girdle=4.2, z_apex=7.4)
    # Flanking baroque scroll ears on lantern shoulders
    eL = np.array([[18.0, 14.0], [27.0, 12.0], [29.0, 0.0], [20.0, -10.0]])
    eR = np.array([[20.0, 18.0], [32.0, 14.0], [33.0, -2.0], [21.0, -14.0]])
    ears = mirror_x_union(build_sculpted_ribbon_mm(eL, eR, prof_baroque_keel(1.8, 6.4, sharpness=0.55), n_s=44, n_u=20, z_base=-1.0))
    m = clip_flat_back_mm(cage + roof + bail + m_v + m_h + flame + bot_drop + ears)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=24.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 24.0)])


def c005_p01_golden_ribbon_clip() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 16.0), (12.0, 12.0), (14.0, -8.0), (8.0, -16.0), (0.0, -12.0)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.2, z_lip=1.8, z_top=5.2, recess_in=4.4, z_recess=3.4)
    st = make_orthogonal_4pt_star_mm(0.0, 0.0, 6.5, 8.0, 8.0, 2.2, 2.2, z_base=2.0, z_skirt=3.6, z_valley=4.6, z_apex=6.6)
    beads = union_all([
        make_domed_bead_mm(bx, by, 1.9, 1.9, z_base=2.2, z_foot=4.8, z_peak=6.6, n_ang=18, n_rad=6)
        for bx, by in ((-7.5, 8.5), (0.0, 12.0), (7.5, 8.5))
    ])
    return apply_standard_mount(clip_flat_back_mm(base + st + beads), "stitch", 28.0, 32.0)


def c005_p02_acolyte_collar_stud() -> mf.Manifold:
    m = motif_faceted_stud_or_button(dia_mm=24.0, shape="diamond", z_top=5.4, mount="stitch")
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.8, 9.8, 9.8, 2.6, 2.6, z_base=2.5, z_skirt=4.6, z_valley=5.4, z_apex=7.2)
    cab = make_domed_bead_mm(0.0, 0.0, 2.8, 2.8, z_base=3.0, z_foot=5.8, z_peak=8.0, n_ang=20, n_rad=7)
    pips = union_all([
        make_domed_bead_mm(px, py, 1.5, 1.5, z_base=2.0, z_foot=4.6, z_peak=6.2, n_ang=16, n_rad=5)
        for px, py in ((0.0, 7.8), (0.0, -7.8), (-6.2, 0.0), (6.2, 0.0))
    ])
    return clip_flat_back(m + cross + cab + pips, z_min=0.0)


def c005_p03_dress_clasp() -> mf.Manifold:
    s = _make_cloud_scroll_pair(2.0, 0.0, 16.0, 12.0, z_foot=1.8, z_peak=5.4, z_base=0.0)
    core = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.0, z_base=0.0, z_girdle=4.4, z_apex=7.0)
    return apply_standard_mount(clip_flat_back_mm(s + core), "magnet_stitch", 36.0, 22.0)


def c005_h04_curved_mantle_clasp() -> mf.Manifold:
    """Curved Phoebe stained-glass gothic trefoil-arch shoulder mantle fastener with sun-cross bezel & cloak bridges."""
    xs = np.linspace(-42.0, 42.0, 15)
    ys = 5.0 * np.cos(0.5 * math.pi * xs / 42.0)
    rail = build_sculpted_ribbon_mm(np.column_stack([xs, ys - 4.2]), np.column_stack([xs, ys + 4.2]), prof_concave_fluted_band(1.8, 5.4, 5.6, 4.0), n_s=64, n_u=20, z_base=-1.0)
    arch_r = _open_beveled_frame_from_poly(np.array([[6.0, 2.0], [18.0, 20.0], [36.0, 12.0], [34.0, -8.0], [12.0, -8.0]]), frame_w=4.0, z_lip=1.8, z_ridge=5.8)
    star = make_radial_star_mm(0.0, 4.0, 8, 17.5, 12.0, 6.2, z_base=-1.0, z_skirt=2.4, z_valley=5.2, z_apex=8.8)
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 4.8, 6.2, z_base=2.4, z_girdle=6.4, z_apex=9.8)
    flat = clip_flat_back_mm(rail + mirror_x_union(arch_r) + star + gem)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=76.0, r_vert=128.0, bridges=[(-24.0, 2.0, 10.4, 2.6, 8.6, "y"), (24.0, 2.0, 10.4, 2.6, 8.6, "y")], max_edge_mm=2.0)


def c005_p04_order_belt_buckle() -> mf.Manifold:
    b = motif_belt_buckle_frame(w_mm=58.0, h_mm=42.0, style="hex", z_top=6.2)
    bar = _beveled_bar_2d((0.0, -19.0), (0.0, 19.0), width=5.4, z_thick=5.8, bevel=0.8)
    st = make_orthogonal_4pt_star_mm(0.0, 0.0, 8.5, 10.5, 10.5, 3.0, 3.0, z_base=1.5, z_skirt=4.6, z_valley=5.8, z_apex=8.4)
    rivs = union_all([
        make_domed_bead_mm(sx * 22.0, sy * 15.0, 2.1, 2.1, z_base=2.5, z_foot=5.4, z_peak=7.2, n_ang=18, n_rad=6)
        for sx in (-1, 1) for sy in (-1, 1)
    ])
    return clip_flat_back(b + bar + st + rivs, z_min=0.0)


def c005_p05_curved_sleeve_sun_plate() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 24.0), (18.0, 18.0), (36.0, 6.0), (34.0, -16.0), (0.0, -22.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.4, z_recess=3.8)
    st = make_radial_star_mm(0.0, 0.0, 8, 16.0, 11.0, 5.2, z_base=2.0, z_skirt=4.2, z_valley=6.0, z_apex=8.8)
    return _curved_wrap_with_clean_bridges(pl + st, r_horiz=44.0, r_vert=None, bridges=[(-24.0, -2.0, 14.0, 2.8, 9.0, "x"), (24.0, -2.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


def c005_p06_curved_acolyte_sash_shield() -> mf.Manifold:
    """Curved Phoebe stained-glass gothic lower-back cape sash anchor shield with 8-ray sun bezel & dual bridges."""
    outer = _sym_poly_from_right([(0.0, 32.0), (26.0, 24.0), (42.0, 8.0), (38.0, -18.0), (18.0, -28.0), (0.0, -32.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=4.0, z_lip=2.2, z_top=6.2, recess_in=7.6, z_recess=4.0)
    st = make_radial_star_mm(0.0, 0.0, 8, 22.0, 15.0, 7.2, z_base=1.8, z_skirt=4.4, z_valley=6.6, z_apex=10.2)
    return _curved_wrap_with_clean_bridges(pl + st, r_horiz=94.0, r_vert=None, bridges=[(-28.0, 0.0, 18.0, 3.2, 9.4, "x"), (28.0, 0.0, 18.0, 3.2, 9.4, "x")], max_edge_mm=2.0)


# ===========================================================================
# C006 — BRANT
# ===========================================================================
def c006_h01_curved_pirate_hat_anchor_crest() -> mf.Manifold:
    """Curved Brant pirate-hat anchor-and-compass crest with beveled fluke anchor, 8-pt compass rose & coiled rope scrolls."""
    # Curved anchor shaft + stock crossbar + twin sweeping beveled fluke arms!
    shaft = _beveled_bar_2d((0.0, -28.0), (0.0, 36.0), width=7.6, z_thick=6.4, bevel=1.3)
    stock = _beveled_bar_2d((-20.0, 24.0), (20.0, 24.0), width=6.4, z_thick=5.8, bevel=1.1)
    # Top anchor ring
    p_in, p_out = _circle_ring_pts(5.8, 9.6, n=48, cy=40.0)
    top_ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(1.8, 5.8, sharpness=0.5), n_u=20, z_base=-0.8)
    # Sweeping C^2 anchor fluke curve (Right -> mirrored L/R) + sharp barbed fluke arrowhead!
    fL = np.array([[0.0, -30.0], [16.0, -26.0], [32.0, -14.0], [42.0, 6.0]])
    fR = np.array([[0.0, -22.0], [14.0, -19.0], [26.0, -9.0], [34.0, 6.0]])
    flukes = mirror_x_union(
        build_sculpted_ribbon_mm(fL, fR, prof_baroque_keel(2.0, 6.8, sharpness=0.65), n_s=56, n_u=22, z_base=-1.0, name="brant_flk")
        + _beveled_polygon_prism(np.array([[30.0, 2.0], [47.0, 1.0], [42.0, 17.0]]), z_thick=6.8, bevel=1.0, z_base=0.0, center_peak_add=0.8)
    )
    # Coiled rope-scroll banner ribbons sweeping behind anchor to ±64 mm
    rL = np.array([[10.0, -18.0], [36.0, -12.0], [58.0, 4.0], [64.0, 14.0]])
    rR = np.array([[10.0, -11.0], [34.0, -4.0], [54.0, 11.0], [60.0, 19.0]])
    ropes = mirror_x_union(build_sculpted_ribbon_mm(rL, rR, prof_concave_fluted_band(1.8, 5.2, 5.4, 3.8), n_s=52, n_u=20, z_base=-1.0))
    # 8-point Mariner's Compass Rose superimposed at anchor center!
    comp = make_radial_star_mm(0.0, -2.0, n_points=8, r_outer_even=24.0, r_outer_odd=16.5, r_valley=8.0, z_base=-1.0, z_skirt=2.6, z_valley=5.6, z_apex=9.4)
    hub = make_domed_bead_mm(0.0, -2.0, 5.8, 5.8, z_base=2.0, z_foot=6.4, z_peak=10.2, n_ang=28, n_rad=9)
    flat = clip_flat_back_mm(shaft + stock + top_ring + flukes + ropes + comp + hub)
    bridges = [(0.0, -2.0, 10.4, 2.6, 8.8, "y"), (-42.0, 4.0, 10.4, 2.6, 8.8, "y"), (42.0, 4.0, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=86.0, r_vert=142.0, bridges=bridges, max_edge_mm=2.1)


def c006_h02_nautical_compass_belt_buckle() -> mf.Manifold:
    """Ornate Brant nautical ship's-helm & compass-rose oval belt buckle with 8 turned handles & webbing channels."""
    p_in, p_out = _circle_ring_pts(22.0, 31.0, n=80, ry_scale=0.84)
    rim = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 7.6, 7.8, 5.4), n_u=28, z_base=-1.5)
    # 8 radial ship's-wheel spokes with turned outer handle pegs!
    spokes = []
    for k in range(8):
        deg = k * 45.0
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        spokes.append(_beveled_bar_2d((0.0, 0.0), (39.0 * ca, 33.0 * sa), width=4.8, z_thick=6.2, bevel=0.9))
        spokes.append(make_domed_bead_mm(39.0 * ca, 33.0 * sa, 3.8, 3.8, z_base=0.0, z_foot=3.0, z_peak=7.2, n_ang=22, n_rad=8))
    # Flanking belt strap bar loops on L & R
    flank_r = _chamfered_box(16.0, 36.0, 6.8, bevel=1.1, cx=38.0, cy=0.0, z0=0.0) - _beveled_slot_cutter(6.0, 24.0, 0.0, 6.8, flare=0.8, cx=40.5, cy=0.0)
    # Crisp 8-point mariner compass rose & faceted center sea-star gem
    comp = make_radial_star_mm(0.0, 0.0, n_points=8, r_outer_even=24.0, r_outer_odd=17.0, r_valley=9.0, z_base=-1.4, z_skirt=2.8, z_valley=6.0, z_apex=10.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 9.8, 9.8, 7.0, 7.0, 4.0, 4.0, z_base=0.0, z_skirt=3.6, z_ridge=9.6, z_groove=5.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 3.8, z_base=4.0, z_girdle=7.6, z_apex=11.4)
    m = clip_flat_back_mm(union_all([rim, mirror_x_union(flank_r), comp, bez, gem] + spokes))
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-24.0, 0.0), (24.0, 0.0)])


def c006_h03_curved_shoulder_harness_plate() -> mf.Manifold:
    """Curved Brant bandolier shoulder harness armor buckle plate with double-fluted border, rivets & 22mm strap bridges."""
    hw, hh = 52.0, 38.0
    outer = _sym_poly_from_right([
        (0.0, hh + 6.0), (34.0, hh), (hw, 18.0), (hw, -18.0), (34.0, -hh), (0.0, -hh - 6.0),
    ])
    plate = _beveled_slab_from_poly(outer, bevel_in=4.4, z_lip=2.2, z_top=6.6, recess_in=8.2, z_recess=4.2, name="brant_sh_pl")
    # Raised crossed nautical cutlass/chevron bars & central compass medallion
    c1 = _beveled_bar_2d((-32.0, -18.0), (32.0, 18.0), width=5.6, z_thick=7.4, bevel=1.0)
    c2 = _beveled_bar_2d((-32.0, 18.0), (32.0, -18.0), width=5.6, z_thick=7.4, bevel=1.0)
    star = make_radial_star_mm(0.0, 0.0, 4, 18.0, 18.0, 7.2, z_base=1.0, z_skirt=4.0, z_valley=6.4, z_apex=9.8)
    rivs = mirror_x_union(
        make_domed_bead_mm(41.0, 16.0, 3.0, 3.0, z_base=1.5, z_foot=5.8, z_peak=8.2, n_ang=22, n_rad=8)
        + make_domed_bead_mm(41.0, -16.0, 3.0, 3.0, z_base=1.5, z_foot=5.8, z_peak=8.2, n_ang=22, n_rad=8)
    )
    flat = clip_flat_back_mm(plate + c1 + c2 + star + rivs)
    bridges = [(-36.0, 0.0, 22.0, 3.4, 9.6, "x"), (36.0, 0.0, 22.0, 3.4, 9.6, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=68.0, r_vert=125.0, bridges=bridges, max_edge_mm=2.1)


def c006_p01_coat_button() -> mf.Manifold:
    base = motif_faceted_stud_or_button(dia_mm=25.0, shape="round", z_top=5.2, mount="stitch")
    st = make_radial_star_mm(0.0, 0.0, 8, 9.2, 6.2, 3.4, z_base=2.5, z_skirt=4.4, z_valley=5.0, z_apex=6.8)
    return clip_flat_back(base + st, z_min=0.0)


def c006_p02_chest_harness_ring() -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, 40, endpoint=False)
    ro = np.column_stack([18.0 * np.cos(ang), 18.0 * np.sin(ang)])
    ri = np.column_stack([12.2 * np.cos(ang), 12.2 * np.sin(ang)])
    ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.0, z_ridge=6.2, z_inner_lip=2.0)
    bar = _chamfered_box(34.0, 6.6, 5.8, bevel=1.0, cx=0.0, cy=-14.5, z0=0.0)
    return clip_flat_back(ring + bar, z_min=0.0)


def c006_p03_boot_buckle() -> mf.Manifold:
    b = motif_belt_buckle_frame(w_mm=48.0, h_mm=34.0, style="rect", z_top=6.0)
    rivs = union_all([make_domed_bead_mm(sx * 21.0, sy * 14.0, 2.2, 2.2, z_base=2.0, z_foot=5.2, z_peak=7.0, n_ang=18, n_rad=6) for sx in (-1, 1) for sy in (-1, 1)])
    return clip_flat_back(b + rivs, z_min=0.0)


def c006_h04_curved_buccaneer_cuff_plate() -> mf.Manifold:
    """Curved Brant swashbuckler forearm cuff armor plate with nautical rope rails, compass rose & dual strap bridges."""
    hw, hh = 46.0, 28.0
    outer = _sym_poly_from_right([(0.0, hh + 6.0), (26.0, hh), (hw, 16.0), (hw, -16.0), (26.0, -hh), (0.0, -hh - 6.0)])
    plate = _beveled_slab_from_poly(outer, bevel_in=3.8, z_lip=2.2, z_top=6.2, recess_in=7.4, z_recess=4.0)
    comp = make_radial_star_mm(0.0, 0.0, 8, 22.0, 15.0, 7.2, z_base=1.5, z_skirt=4.0, z_valley=6.4, z_apex=9.8)
    hub = make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=4.0, z_foot=7.2, z_peak=10.6, n_ang=26, n_rad=9)
    rivs = mirror_x_union(make_domed_bead_mm(36.0, 12.0, 2.6, 2.6, z_base=2.0, z_foot=5.4, z_peak=7.8, n_ang=20, n_rad=7) + make_domed_bead_mm(36.0, -12.0, 2.6, 2.6, z_base=2.0, z_foot=5.4, z_peak=7.8, n_ang=20, n_rad=7))
    flat = clip_flat_back_mm(plate + comp + hub + rivs)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=46.0, r_vert=None, bridges=[(-32.0, 0.0, 18.0, 3.2, 9.4, "x"), (32.0, 0.0, 18.0, 3.2, 9.4, "x")], max_edge_mm=2.0)


def c006_p04_lapel_anchor_brooch() -> mf.Manifold:
    shaft = _beveled_bar_2d((0.0, -16.0), (0.0, 18.0), width=5.6, z_thick=5.6, bevel=0.9)
    stock = _beveled_bar_2d((-12.0, 11.0), (12.0, 11.0), width=4.8, z_thick=5.2, bevel=0.8)
    fL = np.array([[0.0, -18.0], [10.0, -15.0], [17.0, -4.0]])
    fR = np.array([[0.0, -12.0], [8.0, -10.0], [13.0, -3.0]])
    flk = mirror_x_union(build_sculpted_ribbon_mm(fL, fR, prof_baroque_keel(1.8, 5.8, sharpness=0.62), n_s=36, n_u=16, z_base=0.0))
    eye = make_jump_ring_eyelet(0.0, 20.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.6)
    return apply_standard_mount(clip_flat_back_mm(shaft + stock + flk + eye), "magnet_stitch", 36.0, 42.0)


def c006_p05_curved_boot_anchor_guard() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 26.0), (22.0, 20.0), (38.0, 8.0), (36.0, -18.0), (0.0, -24.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.6, z_lip=2.2, z_top=6.0, recess_in=6.8, z_recess=4.0)
    bar_v = _beveled_bar_2d((0.0, -16.0), (0.0, 16.0), width=5.2, z_thick=7.6, bevel=0.8)
    bar_h = _beveled_bar_2d((-14.0, 8.0), (14.0, 8.0), width=4.6, z_thick=7.2, bevel=0.8)
    riv = mirror_x_union(make_domed_bead_mm(26.0, 6.0, 2.6, 2.6, z_base=2.0, z_foot=5.4, z_peak=7.8, n_ang=18, n_rad=6))
    return _curved_wrap_with_clean_bridges(pl + bar_v + bar_h + riv, r_horiz=48.0, r_vert=None, bridges=[(-26.0, -4.0, 16.0, 3.0, 9.2, "x"), (26.0, -4.0, 16.0, 3.0, 9.2, "x")], max_edge_mm=2.0)


# ===========================================================================
# C007 — CANTARELLA
# ===========================================================================
def c007_h01_venetian_umbrella_chest_brooch() -> mf.Manifold:
    """Scalloped Fisalia Venetian umbrella / jellyfish dome chest brooch with 7 fluted canopy ribs & triple pearl drops."""
    # Scalloped parasol canopy silhouette (strictly non-crossing CCW: top +38->-38, bottom -38->+38!)
    pts_top = []
    for a in np.linspace(0.0, math.pi, 37):
        pts_top.append((38.0 * math.cos(a), 4.0 + 30.0 * math.sin(a)))
    pts_bot = []
    for k in range(0, 37):
        t = k / 36.0
        x = -38.0 + 76.0 * t
        scallop = -4.2 * abs(math.sin(6.0 * math.pi * t))
        pts_bot.append((x, 2.0 + scallop))
    canopy_poly = _ensure_ccw(np.asarray(pts_top + pts_bot[1:-1], dtype=np.float64))
    canopy = _beveled_slab_from_poly(canopy_poly, bevel_in=2.8, z_lip=2.2, z_top=6.2, name="cant_canopy")
    # 7 sculpted C^2 umbrella canopy ribs fanning cleanly from hub arc (zero coincident vertex pinch!)
    ribs = []
    for k in range(7):
        x_end = -34.0 + 11.333 * k
        x_hub = -4.8 + 1.6 * k
        zb = 1.6 + 0.06 * k
        rL = np.array([[x_hub - 1.1, 30.0], [0.45 * x_end - 1.6, 18.0], [x_end - 1.8, 1.0]])
        rR = np.array([[x_hub + 1.1, 30.0], [0.45 * x_end + 1.6, 18.0], [x_end + 1.8, 1.0]])
        ribs.append(build_sculpted_ribbon_mm(rL, rR, prof_baroque_keel(3.2, 8.2, sharpness=0.65), n_s=40, n_u=18, z_base=zb, name="cant_rib"))
    # Central umbrella stem + crowning trefoil finial + triple cascading baroque pearl drops (staggered z_base!)
    stem = _beveled_bar_2d((0.0, -34.0), (0.0, 44.0), width=5.6, z_thick=7.6, bevel=1.0, z_base=-1.2)
    crown = make_orthogonal_4pt_star_mm(0.0, 44.0, 10.0, 13.0, 8.0, 3.2, 3.2, z_base=-1.35, z_skirt=2.2, z_valley=4.8, z_apex=8.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 14.0, 10.8, 13.6, 7.6, 9.8, 4.4, 5.8, z_base=1.8, z_skirt=4.0, z_ridge=9.2, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 4.2, 5.6, z_base=3.4, z_girdle=7.0, z_apex=11.0)
    drops = [
        make_domed_bead_mm(0.0, -34.0, 6.2, 8.6, z_base=-1.45, z_foot=2.6, z_peak=8.2, n_ang=28, n_rad=10),
        make_domed_bead_mm(-19.0, -20.0, 4.8, 6.6, z_base=-1.45, z_foot=2.4, z_peak=7.2, n_ang=24, n_rad=9),
        make_domed_bead_mm(19.0, -20.0, 4.8, 6.6, z_base=-1.45, z_foot=2.4, z_peak=7.2, n_ang=24, n_rad=9),
        _beveled_bar_2d((-19.0, 4.0), (-19.0, -20.0), width=3.8, z_thick=5.8, bevel=0.65, z_base=-1.1),
        _beveled_bar_2d((19.0, 4.0), (19.0, -20.0), width=3.8, z_thick=5.8, bevel=0.65, z_base=-1.1),
    ]
    m = clip_flat_back_mm(union_all([canopy, stem, crown, bez, gem] + ribs + drops))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 14.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 14.0, 8.2)], stitches_xy=[(-18.0, 8.0), (18.0, 8.0)])


def c007_h02_pearl_cage_hairclip() -> mf.Manifold:
    """Curved Cantarella pearl-cage filigree hairclip cradling 3 graduated baroque pearls inside openwork scrolls."""
    p_in, p_out = _circle_ring_pts(17.0, 22.5, n=64, ry_scale=0.68)
    cage = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(1.8, 5.8, 6.0, 4.2), n_u=24, z_base=-1.0)
    # Pierced diagonal filigree cage ribs + swept baroque wing tails on L & R
    bars = [
        _beveled_bar_2d((-20.0, 0.0), (20.0, 0.0), width=4.0, z_thick=5.0, bevel=0.7),
        _beveled_bar_2d((-12.0, -13.0), (12.0, 13.0), width=3.2, z_thick=4.6, bevel=0.6),
        _beveled_bar_2d((-12.0, 13.0), (12.0, -13.0), width=3.2, z_thick=4.6, bevel=0.6),
    ]
    wL = np.array([[18.0, 4.0], [32.0, 10.0], [42.0, 2.0], [34.0, -8.0]])
    wR = np.array([[18.0, -2.0], [30.0, 4.0], [38.0, -2.0], [30.0, -10.0]])
    wings = mirror_x_union(build_sculpted_ribbon_mm(wL, wR, prof_baroque_keel(1.8, 5.6, sharpness=0.58), n_s=44, n_u=20, z_base=-1.0))
    # 3 lush graduated domed baroque pearls nestled inside cage!
    pearls = [
        make_domed_bead_mm(0.0, 0.0, 7.2, 7.2, z_base=0.0, z_foot=3.0, z_peak=9.6, n_ang=32, n_rad=11),
        make_domed_bead_mm(-13.5, 0.0, 5.0, 5.0, z_base=0.0, z_foot=2.6, z_peak=7.6, n_ang=26, n_rad=9),
        make_domed_bead_mm(13.5, 0.0, 5.0, 5.0, z_base=0.0, z_foot=2.6, z_peak=7.6, n_ang=26, n_rad=9),
    ]
    flat = clip_flat_back_mm(union_all([cage, wings] + bars + pearls))
    bridges = [(-18.0, 0.0, 10.4, 2.6, 8.6, "y"), (18.0, 0.0, 10.4, 2.6, 8.6, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=76.0, r_vert=126.0, bridges=bridges, max_edge_mm=2.0)


def c007_h03_curved_gothic_choker_clasp() -> mf.Manifold:
    """Neck-contoured Cantarella gothic lace choker centerpiece with pointed arch filigree & faceted violet teardrop."""
    half_w = 50.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 5.0 * np.cos(0.5 * math.pi * xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 4.4]), np.column_stack([xs, ys + 4.4]),
        prof_concave_fluted_band(1.8, 5.2, 5.4, 3.8), n_s=72, n_u=22, z_base=-1.0,
    )
    # Gothic openwork side scrolls framing center teardrop
    sL = np.array([[8.0, 4.0], [22.0, 15.0], [38.0, 11.0], [44.0, 0.5]])
    sR = np.array([[10.0, 8.5], [25.0, 20.0], [42.0, 15.0], [48.0, 2.5]])
    scrolls = mirror_x_union(
        build_sculpted_ribbon_mm(sL, sR, prof_baroque_keel(1.8, 5.8, sharpness=0.60), n_s=44, n_u=20, z_base=-1.0)
        + _beveled_bar_2d((24.0, 3.5), (24.0, 17.5), width=3.6, z_thick=4.8, bevel=0.65)
    )
    # Central gothic teardrop jewel pendant
    td = _beveled_slab_from_poly(_teardrop_poly(12.0, 18.0, 16.0, n=36), bevel_in=2.6, z_lip=2.2, z_top=6.8, name="cant_chk_td").translate([0.0, -4.0, 0.0])
    gem = make_faceted_diamond_gem_mm(0.0, -5.0, 6.0, 9.8, z_base=2.2, z_girdle=6.2, z_apex=9.8)
    pearls = mirror_x_union(make_domed_bead_mm(24.0, 16.5, 3.2, 3.2, z_base=0.0, z_foot=2.8, z_peak=7.0, n_ang=22, n_rad=8))
    flat = clip_flat_back_mm(band + scrolls + td + gem + pearls)
    bridges = [(-36.0, 2.0, 14.0, 2.8, 9.0, "x"), (36.0, 2.0, 14.0, 2.8, 9.0, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=62.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c007_p01_corset_chain_link() -> mf.Manifold:
    """Sculpted Fisalia fluted filigree oval corset chain link with twin pearl waist bosses."""
    p_in, p_out = _circle_ring_pts(16.0, 22.0, n=52, ry_scale=0.46)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(1.6, 5.2, 5.4, 3.8), n_u=18, z_base=0.0)
    pearls = mirror_x_union(make_domed_bead_mm(19.0, 0.0, 2.5, 2.5, z_base=1.0, z_foot=4.4, z_peak=6.4, n_ang=18, n_rad=6))
    return clip_flat_back(ring + pearls, z_min=0.0)


def c007_p02_cuff_stud() -> mf.Manifold:
    m = motif_rosette_flower_clasp(dia_mm=22.0, n_petals=6, z_top=4.8, mount="stitch")
    pearl = make_domed_bead_mm(0.0, 0.0, 4.4, 4.4, z_base=2.2, z_foot=4.6, z_peak=7.6, n_ang=24, n_rad=8)
    return clip_flat_back(m + pearl, z_min=0.0)


def c007_p03_drop_finial() -> mf.Manifold:
    td = _beveled_slab_from_poly(_teardrop_poly(9.5, 16.0, 12.0, n=32), bevel_in=2.0, z_lip=1.8, z_top=5.6)
    eye = make_jump_ring_eyelet(0.0, 18.0, outer_r=3.6, hole_r=1.65, z_base=0.0, z_top=3.4)
    p = make_domed_bead_mm(0.0, -2.0, 4.2, 5.8, z_base=2.0, z_foot=5.0, z_peak=7.6, n_ang=24, n_rad=8)
    return clip_flat_back(td + eye + p, z_min=0.0)


def c007_h04_curved_fisalia_wrist_cuff() -> mf.Manifold:
    """Curved Cantarella scalloped jellyfish-lace wrist cuff arch with 3 baroque pearls & twin elastic bridges."""
    xs = np.linspace(-44.0, 44.0, 15)
    t_r = build_sculpted_ribbon_mm(np.column_stack([xs, np.full_like(xs, 8.0)]), np.column_stack([xs, np.full_like(xs, 14.5)]), prof_concave_fluted_band(1.8, 5.2, 5.4, 3.8), n_s=60, n_u=20, z_base=-1.0)
    b_r = build_sculpted_ribbon_mm(np.column_stack([xs, np.full_like(xs, -14.5)]), np.column_stack([xs, np.full_like(xs, -8.0)]), prof_concave_fluted_band(1.8, 5.2, 5.4, 3.8), n_s=60, n_u=20, z_base=-1.0)
    lace = mirror_x_union(
        _beveled_bar_2d((16.0, -12.0), (24.0, 12.0), width=3.8, z_thick=4.8, bevel=0.7)
        + _beveled_bar_2d((24.0, 12.0), (38.0, -12.0), width=3.8, z_thick=4.8, bevel=0.7)
        + _beveled_bar_2d((40.0, -12.0), (40.0, 12.0), width=5.2, z_thick=5.2, bevel=0.8)
        + make_domed_bead_mm(24.0, 0.0, 4.4, 4.4, z_base=0.0, z_foot=2.8, z_peak=7.4, n_ang=24, n_rad=8)
    )
    center = make_domed_bead_mm(0.0, 0.0, 7.6, 10.2, z_base=0.0, z_foot=3.2, z_peak=9.4, n_ang=32, n_rad=10)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 18.0, 10.4, 13.6, 6.4, 8.6, z_base=-1.0, z_skirt=2.6, z_ridge=7.6, z_groove=4.6)
    flat = clip_flat_back_mm(t_r + b_r + lace + bez + center)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=38.0, r_vert=None, bridges=[(-32.0, 0.0, 14.0, 3.0, 8.8, "x"), (32.0, 0.0, 14.0, 3.0, 8.8, "x")], max_edge_mm=1.9)


def c007_p04_venetian_waist_medallion() -> mf.Manifold:
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    r_sc = 1.0 + 0.06 * np.cos(10.0 * ang)
    o = np.column_stack([26.0 * r_sc * np.cos(ang), 21.0 * r_sc * np.sin(ang)])
    base_full = _shared_beveled_poly(o, z_thick=6.0, bevel=1.5, z_base=0.0, bot_bevel=0.35, name="cant_med")
    oval_in = np.column_stack([18.5 * np.cos(ang), 14.0 * np.sin(ang)])
    recess_cut = _shared_beveled_poly(oval_in, z_thick=3.2, bevel=0.5, z_base=3.8, bot_bevel=0.0, name="cant_rec")
    base = base_full - recess_cut
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.6, 10.6, z_base=2.2, z_girdle=6.2, z_apex=9.2)
    return apply_standard_mount(clip_flat_back_mm(base + gem), "brooch_magnet", 52.0, 42.0)


def c007_p05_curved_thigh_lace_arch() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 24.0), (20.0, 18.0), (38.0, 4.0), (34.0, -16.0), (0.0, -22.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.4, z_recess=3.8)
    pearl = make_domed_bead_mm(0.0, 0.0, 7.2, 9.6, z_base=2.0, z_foot=5.2, z_peak=9.2, n_ang=28, n_rad=9)
    return _curved_wrap_with_clean_bridges(pl + pearl, r_horiz=74.0, r_vert=None, bridges=[(-24.0, -2.0, 16.0, 3.0, 9.2, "x"), (24.0, -2.0, 16.0, 3.0, 9.2, "x")], max_edge_mm=2.0)


# ===========================================================================
# C008 — PHROLOVA
# ===========================================================================
def c008_h01_spider_lily_hair_brooch() -> mf.Manifold:
    """Sculpted Phrolova 6-petal gothic red spider-lily (Higanbana) hair brooch with arching stamen pearls."""
    parts = []
    # Solid ornate gothic hub disc tying all 6 petals & stamens
    p_in, p_out = _circle_ring_pts(8.0, 14.5, n=56)
    parts.append(build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(2.0, 6.4, sharpness=0.55), n_u=22, z_base=-1.4))
    # 6 dramatic recurved spider-lily petals with sweeping organic curve!
    for k in range(6):
        deg = 90.0 + k * 60.0
        parts.append(_make_faceted_petal_ribbon(0.0, 0.0, length=38.0, width=14.5, ang_deg=deg, z_foot=2.0, z_peak=8.0, z_base=-1.4, curve_x=5.8 if (k % 2 == 0) else -5.8))
    # 6 slender arching spider-lily stamen filaments tipped with domed anther pearls!
    for k in range(6):
        deg = 60.0 + k * 60.0
        s_L = np.array([[-1.2, 6.0], [-2.0, 20.0], [-0.4, 34.0], [2.4, 42.0]])
        s_R = np.array([[1.2, 6.0], [0.8, 20.0], [2.2, 33.5], [4.6, 41.5]])
        parts.append(build_sculpted_ribbon_mm(_rot_pts(s_L, deg - 90.0), _rot_pts(s_R, deg - 90.0), prof_baroque_keel(1.8, 5.8, sharpness=0.62), n_s=36, n_u=16, z_base=-1.2, min_tip_w_mm=1.6))
        tip = _rot_pts(np.array([[3.5, 42.0]]), deg - 90.0)[0]
        parts.append(make_domed_bead_mm(float(tip[0]), float(tip[1]), 3.0, 3.0, z_base=-0.8, z_foot=2.6, z_peak=6.8, n_ang=20, n_rad=8))
    # Center gothic bezel + crimson diamond gem
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 10.6, 10.6, 7.6, 7.6, 4.4, 4.4, z_base=-1.2, z_skirt=3.2, z_ridge=9.2, z_groove=5.2))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.2, 4.2, z_base=3.2, z_girdle=7.0, z_apex=11.0))
    m = clip_flat_back_mm(union_all(parts))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0), magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, -14.0)])


def c008_h02_curved_rosette_eyepatch() -> mf.Manifold:
    """Mannequin-contoured Phrolova sculpted rosette gothic eye-patch with overlapping petals & twin temple elastic bridges."""
    # Ergonomic cupped gothic oval eye-patch backplate (64 x 52 mm)
    ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
    ov = np.column_stack([32.0 * np.cos(ang), 25.5 * np.sin(ang)])
    shell = _beveled_slab_from_poly(ov, bevel_in=3.4, z_lip=2.2, z_top=5.2, name="phr_ep_shell")
    # Outer 6-petal rosette layer + inner offset 6-petal rosette dome!
    petals = []
    for k in range(6):
        petals.append(_make_faceted_petal_ribbon(0.0, 0.0, length=24.5, width=16.0, ang_deg=k * 60.0, z_foot=2.6, z_peak=7.6, z_base=0.0, curve_x=2.2))
        petals.append(_make_faceted_petal_ribbon(0.0, 0.0, length=16.5, width=11.5, ang_deg=k * 60.0 + 30.0, z_foot=3.6, z_peak=9.2, z_base=1.0, curve_x=-1.8))
    # Swept gothic lace scroll borders framing left/right cheek edges + central rose heart gem
    sL = np.array([[22.0, -16.0], [32.0, -10.0], [36.0, 4.0], [28.0, 18.0]])
    sR = np.array([[25.0, -19.0], [36.5, -11.0], [40.5, 5.0], [31.0, 21.0]])
    lace = mirror_x_union(build_sculpted_ribbon_mm(sL, sR, prof_baroque_keel(2.0, 6.4, sharpness=0.58), n_s=40, n_u=18, z_base=0.0))
    core = make_domed_bead_mm(0.0, 0.0, 6.4, 6.4, z_base=2.0, z_foot=6.4, z_peak=10.6, n_ang=32, n_rad=10)
    flat = clip_flat_back_mm(union_all([shell, lace, core] + petals))
    bridges = [(-25.0, 0.0, 10.4, 2.6, 9.2, "x"), (25.0, 0.0, 10.4, 2.6, 9.2, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=76.0, r_vert=124.0, bridges=bridges, max_edge_mm=2.0)


def c008_h03_conductor_baton_waist_clasp() -> mf.Manifold:
    """Phrolova ornate conductor baton-clip / gothic lyre waist clasp with musical scroll ribbons & diamond jewel."""
    # Intertwined twin musical-lyre gothic scroll arches (perpendicular centerline rails -> zero twist!)
    l1_L, l1_R = _ribbon_lr_from_centerline(
        [(5.0, -26.0), (21.0, -19.5), (33.2, -2.0), (31.0, 19.5), (17.0, 26.5), (11.0, 17.5)],
        [2.6, 3.0, 3.2, 3.0, 2.4, 1.8],
        n_out=26,
    )
    lyre = mirror_x_union(build_sculpted_ribbon_mm(l1_L, l1_R, prof_baroque_keel(2.0, 7.6, sharpness=0.60), n_s=72, n_u=24, z_base=-1.4))
    # Horizontal musical staff-bars tying the lyre frame
    bars = [
        _beveled_bar_2d((-32.0, -8.0), (32.0, -8.0), width=4.6, z_thick=5.8, bevel=0.8),
        _beveled_bar_2d((-32.0, 8.0), (32.0, 8.0), width=4.6, z_thick=5.8, bevel=0.8),
        _beveled_bar_2d((0.0, -26.0), (0.0, 24.0), width=6.4, z_thick=6.4, bevel=1.0),
    ]
    # Baton cradle diamond bezel + proud faceted crimson gem + musical note pearls
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.6, 15.6, 9.0, 11.4, 5.2, 6.8, z_base=-1.2, z_skirt=3.2, z_ridge=9.6, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.0, 6.6, z_base=3.4, z_girdle=7.0, z_apex=11.4)
    notes = mirror_x_union(make_domed_bead_mm(20.0, 8.0, 3.6, 2.8, z_base=0.0, z_foot=4.6, z_peak=7.6, n_ang=22, n_rad=8))
    m = clip_flat_back_mm(union_all([lyre, bez, gem, notes] + bars))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-20.0, -8.0), (20.0, -8.0)])


def c008_p01_lace_ribbon_clasp() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 14.0), (16.0, 10.0), (18.0, -10.0), (0.0, -14.0)])
    fr = _open_beveled_frame_from_poly(outer, frame_w=4.4, z_lip=1.8, z_ridge=5.4)
    bar = _beveled_bar_2d((0.0, -12.0), (0.0, 12.0), width=4.6, z_thick=5.2, bevel=0.7)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.8, z_base=0.0, z_girdle=4.4, z_apex=7.2)
    return apply_standard_mount(clip_flat_back_mm(fr + bar + gem), "stitch", 36.0, 28.0)


def c008_p02_diamond_coat_stud() -> mf.Manifold:
    m = motif_faceted_stud_or_button(dia_mm=22.0, shape="diamond", z_top=5.2, mount="stitch")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 7.6, 9.6, 5.6, 7.2, 3.6, 4.8, z_base=2.0, z_skirt=4.2, z_ridge=6.4, z_groove=4.6)
    g = make_faceted_diamond_gem_mm(0.0, 0.0, 3.6, 4.8, z_base=2.6, z_girdle=5.2, z_apex=7.4)
    pips = union_all([
        make_domed_bead_mm(px, py, 1.5, 1.5, z_base=2.0, z_foot=4.6, z_peak=6.0, n_ang=16, n_rad=5)
        for px, py in ((0.0, 8.2), (0.0, -8.2), (-6.8, 0.0), (6.8, 0.0))
    ])
    return clip_flat_back(m + bez + g + pips, z_min=0.0)


def c008_p03_collar_clip() -> mf.Manifold:
    return motif_collar_tip_spear(w_mm=26.0, h_mm=34.0, with_clip_slot=True)


def c008_h04_curved_gothic_armband() -> mf.Manifold:
    """Curved Phrolova gothic spider-lily lace cuff armband with swept petal scrolls & dual elastic bridges."""
    xs = np.linspace(-46.0, 46.0, 15)
    ys = 5.0 * np.cos(0.5 * math.pi * xs / 46.0)
    band = build_sculpted_ribbon_mm(np.column_stack([xs, ys - 5.2]), np.column_stack([xs, ys + 5.2]), prof_concave_fluted_band(1.8, 5.4, 5.6, 3.8), n_s=68, n_u=22, z_base=-1.0)
    petals = union_all([_make_faceted_petal_ribbon(0.0, 4.0, length=21.0, width=10.5, ang_deg=deg, z_foot=2.0, z_peak=7.4, z_base=-0.8) for deg in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)])
    sL = np.array([[14.0, 6.0], [28.0, 16.0], [42.0, 12.0]])
    sR = np.array([[14.0, 1.0], [28.0, 10.0], [42.0, 6.0]])
    scr = mirror_x_union(build_sculpted_ribbon_mm(sL, sR, prof_baroque_keel(1.8, 6.2, sharpness=0.62), n_s=44, n_u=18, z_base=-1.0))
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 5.4, 7.2, z_base=2.2, z_girdle=6.4, z_apex=10.2)
    flat = clip_flat_back_mm(band + petals + scr + gem)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=42.0, r_vert=None, bridges=[(-34.0, 2.0, 15.0, 3.0, 9.0, "x"), (34.0, 2.0, 15.0, 3.0, 9.0, "x")], max_edge_mm=2.0)


def c008_p05_curved_boot_rosette_plate() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 24.0), (18.0, 18.0), (36.0, 6.0), (34.0, -16.0), (0.0, -22.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.4, z_recess=3.8)
    ros = motif_rosette_flower_clasp(dia_mm=28.0, n_petals=6, z_top=7.6, mount="none")
    return _curved_wrap_with_clean_bridges(pl + ros, r_horiz=46.0, r_vert=None, bridges=[(-24.0, -2.0, 14.0, 2.8, 9.0, "x"), (24.0, -2.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


# ===========================================================================
# C009 — CHANGLI (Flagged: Sculpted Phoenix Feather Plumes)
# ===========================================================================
def c009_h01_phoenix_fan_hairpin() -> mf.Manifold:
    """Changli openwork Huanglong folding phoenix-fan hair crest with 7 radiating C^2 flame ribs & vermilion gem."""
    parts = []
    # Scalloped arched upper fan rim (span 132 deg, r=38..46 mm)
    ang = np.linspace(math.radians(24.0), math.radians(156.0), 48)
    r_w = 45.0 + 2.8 * np.cos(12.0 * (ang - math.pi * 0.5))
    rim_in = np.column_stack([36.5 * np.cos(ang), 36.5 * np.sin(ang) - 10.0])
    rim_out = np.column_stack([r_w * np.cos(ang), r_w * np.sin(ang) - 10.0])
    parts.append(build_sculpted_ribbon_mm(rim_in, rim_out, prof_concave_fluted_band(2.0, 6.8, 7.0, 4.6), n_s=84, n_u=24, z_base=-1.4, name="chg_fan_rim"))
    # Inner concentric cloud arc tying the ribs
    in2 = np.column_stack([21.0 * np.cos(ang), 21.0 * np.sin(ang) - 10.0])
    out2 = np.column_stack([25.5 * np.cos(ang), 25.5 * np.sin(ang) - 10.0])
    parts.append(build_sculpted_ribbon_mm(in2, out2, prof_baroque_keel(1.8, 5.8, sharpness=0.58), n_s=64, n_u=20, z_base=-1.3))
    # 7 sculpted flame-feather fan ribs radiating from pivot (0, -10) to rim!
    for k in range(7):
        deg = 24.0 + k * 22.0
        parts.append(_make_faceted_petal_ribbon(0.0, -10.0, length=46.0 if k == 3 else 41.5, width=9.4 if k == 3 else 7.6, ang_deg=deg, z_foot=1.8, z_peak=7.6 if k == 3 else 6.6, z_base=-1.4))
    # Phoenix pivot hub + faceted cinnabar flame diamond + lower cloud tassel bail
    hub = make_beveled_diamond_bezel_mm(0.0, -8.0, 12.0, 12.0, 8.8, 8.8, 5.0, 5.0, z_base=-1.4, z_skirt=2.8, z_ridge=8.8, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, -8.0, 4.8, 4.8, z_base=3.0, z_girdle=6.6, z_apex=10.6)
    bail = make_jump_ring_eyelet(0.0, -23.0, outer_r=4.6, hole_r=2.1, z_base=-0.6, z_top=4.2)
    parts.extend([hub, gem, bail])
    m = clip_flat_back_mm(union_all(parts))
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, -8.0), magnets_xy=[(0.0, 12.0, 6.2)], stitches_xy=[(-22.0, 14.0), (22.0, 14.0)])


def c009_h02_huanglong_cloud_collar_clasp() -> mf.Manifold:
    """Curved Changli Huanglong auspicious cloud-scroll collar clasp with C^2 Xiangyun volutes & flame-pearl cabochon."""
    xs = np.linspace(-54.0, 54.0, 15)
    ys = 6.0 * np.cos(0.5 * math.pi * xs / 54.0)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - 4.2]), np.column_stack([xs, ys + 4.2]),
        prof_concave_fluted_band(1.8, 5.2, 5.4, 3.8), n_s=72, n_u=22, z_base=-1.0,
    )
    vol1 = _make_cloud_scroll_pair(8.0, 6.0, 36.0, 22.0, z_foot=1.8, z_peak=6.8, z_base=-1.1)
    vol2 = _make_cloud_scroll_pair(14.0, 4.0, 28.0, 14.0, z_foot=1.8, z_peak=6.0, z_base=-1.3).mirror([0.0, 1.0, 0.0])
    # Central flame-crest lotus collar & cabochon jewel
    flame = make_orthogonal_4pt_star_mm(0.0, 8.0, 12.0, 18.0, 12.0, 4.4, 4.4, z_base=-1.0, z_skirt=2.4, z_valley=5.4, z_apex=8.8)
    pearl = make_domed_bead_mm(0.0, 7.0, 6.4, 8.2, z_base=1.5, z_foot=5.0, z_peak=10.2, n_ang=32, n_rad=11)
    flat = clip_flat_back_mm(band + vol1 + vol2 + flame + pearl)
    bridges = [(-38.0, 2.5, 12.0, 2.8, 8.8, "x"), (38.0, 2.5, 12.0, 2.8, 8.8, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=70.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c009_h03_octagonal_jade_waist_medallion() -> mf.Manifold:
    """Stepped Huanglong octagonal jade waist medallion with pierced cloud fretwork, phoenix-flame center & cord bails."""
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    oct_o = np.column_stack([31.0 * np.cos(ang8), 31.0 * np.sin(ang8)])
    frame = _open_beveled_frame_from_poly(oct_o, frame_w=5.8, z_lip=2.2, z_ridge=7.6, name="chg_oct_fr")
    # Recessed octagonal jade backing tablet sitting cleanly inside frame
    oct_in = np.column_stack([27.0 * np.cos(ang8), 27.0 * np.sin(ang8)])
    tablet = _beveled_polygon_prism(oct_in, z_thick=4.6, bevel=0.8, z_base=0.0, name="chg_oct_tab")
    # Raised inner filigree ring + Huanglong phoenix-flame diamond motif
    p_in, p_out = _circle_ring_pts(15.0, 19.2, n=56)
    in_ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(3.4, 7.6, sharpness=0.55), n_u=20, z_base=1.0)
    flame = make_radial_star_mm(0.0, 0.0, 6, 15.5, 11.5, 5.8, z_base=1.5, z_skirt=4.6, z_valley=6.4, z_apex=10.2)
    # 8 corner cloud beads + top & bottom reinforced tassel eyelets
    beads = union_all([make_domed_bead_mm(26.5 * math.cos(a), 26.5 * math.sin(a), 2.2, 2.2, z_base=2.0, z_foot=6.2, z_peak=8.6, n_ang=18, n_rad=7) for a in ang8])
    b_top = make_jump_ring_eyelet(0.0, 31.8, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.8) + _chamfered_box(6.4, 6.0, 4.8, bevel=0.7, cx=0.0, cy=28.0, z0=0.0)
    b_bot = make_jump_ring_eyelet(0.0, -31.8, outer_r=4.8, hole_r=2.0, z_base=0.0, z_top=4.4) + _chamfered_box(6.0, 6.0, 4.4, bevel=0.7, cx=0.0, cy=-28.0, z0=0.0)
    m = clip_flat_back_mm(frame + tablet + in_ring + flame + beads + b_top + b_bot)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 15.0), (0.0, -15.0)])


def c009_p01_cuff_trim_plaque() -> mf.Manifold:
    pts = np.array([[-18.0, -8.5], [18.0, -8.5], [21.0, 0.0], [18.0, 8.5], [-18.0, 8.5], [-21.0, 0.0]], dtype=np.float64)
    base = _beveled_slab_from_poly(pts, bevel_in=2.2, z_lip=1.8, z_top=5.2, recess_in=4.0, z_recess=3.6)
    vol = _make_cloud_scroll_pair(1.5, 0.0, 14.0, 6.5, z_foot=3.2, z_peak=5.8, z_base=1.5)
    return apply_standard_mount(clip_flat_back_mm(base + vol), "stitch", 42.0, 17.0)


def c009_p02_tassel_drop() -> mf.Manifold:
    return motif_cord_aglet(dia_mm=12.0, height_mm=26.0)


def c009_p03_coat_button() -> mf.Manifold:
    m = motif_rosette_flower_clasp(dia_mm=22.0, n_petals=5, z_top=5.2, mount="none").rotate([0.0, 0.0, 18.0])
    return apply_standard_mount(m, "stitch", 22.0, 22.0)


def c009_h04_curved_vermilion_shoulder_guard() -> mf.Manifold:
    """Curved Changli layered flame-cloud shoulder cloak guard with C^2 Xiangyun volutes & dual cloak-pin bridges."""
    hw, hh = 46.0, 24.0
    outer = _sym_poly_from_right([(0.0, hh + 8.0), (24.0, hh), (hw, 8.0), (40.0, -18.0), (18.0, -hh), (0.0, -hh - 4.0)])
    base = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.8, z_recess=3.8)
    vol = _make_cloud_scroll_pair(4.0, 2.0, 34.0, 18.0, z_foot=3.2, z_peak=7.6, z_base=1.0)
    flame = make_radial_star_mm(0.0, 2.0, 6, 16.0, 11.5, 5.6, z_base=1.5, z_skirt=4.4, z_valley=6.4, z_apex=9.8)
    flat = clip_flat_back_mm(base + vol + flame)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=74.0, r_vert=126.0, bridges=[(-30.0, 0.0, 10.4, 2.6, 8.8, "y"), (30.0, 0.0, 10.4, 2.6, 8.8, "y")], max_edge_mm=2.0)


def c009_p04_huanglong_sash_buckle() -> mf.Manifold:
    b = motif_belt_buckle_frame(w_mm=56.0, h_mm=38.0, style="rect", z_top=6.2)
    bar = _beveled_bar_2d((0.0, -17.0), (0.0, 17.0), width=5.4, z_thick=5.8, bevel=0.8)
    cab = make_domed_bead_mm(0.0, 0.0, 6.2, 8.2, z_base=2.0, z_foot=5.4, z_peak=8.6, n_ang=24, n_rad=8)
    rivs = union_all([
        make_domed_bead_mm(sx * 24.0, sy * 15.0, 2.2, 2.2, z_base=2.5, z_foot=5.4, z_peak=7.4, n_ang=18, n_rad=6)
        for sx in (-1, 1) for sy in (-1, 1)
    ])
    return clip_flat_back(b + bar + cab + rivs, z_min=0.0)


def c009_p05_curved_waist_side_plaque() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 22.0), (22.0, 18.0), (38.0, 8.0), (38.0, -8.0), (22.0, -18.0), (0.0, -22.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.4, z_recess=3.8)
    vol = _make_cloud_scroll_pair(2.0, 0.0, 26.0, 14.0, z_foot=3.2, z_peak=7.2, z_base=1.0)
    return _curved_wrap_with_clean_bridges(pl + vol, r_horiz=90.0, r_vert=None, bridges=[(-26.0, 0.0, 16.0, 3.0, 9.2, "x"), (26.0, 0.0, 16.0, 3.0, 9.2, "x")], max_edge_mm=2.0)


# ===========================================================================
# C010 — CAMELLYA (Flagged: Organic Blooming Vine Tendrils)
# ===========================================================================
def c010_h01_camellia_filigree_chest_brooch() -> mf.Manifold:
    """Lush double-tier sculpted 6-petal Camellia filigree chest brooch with gothic calyx leaves & golden stamen dome."""
    parts = []
    # 6 spiky thorny calyx leaves peeking between the camellia petals!
    for k in range(6):
        deg = k * 60.0 + 30.0
        parts.append(_faceted_radial_spike(12.0, 39.0, deg, base_half_w=6.8, z_thick=4.6, z_peak=6.2))
    # Outer tier: 6 lush concave-fluted C^2 sculpted Camellia petals
    for k in range(6):
        deg = k * 60.0
        parts.append(_make_faceted_petal_ribbon(0.0, 0.0, length=35.0, width=21.0, ang_deg=deg, z_foot=2.0, z_peak=7.6, z_base=-1.4))
    # Inner offset tier: 6 proud sculpted cupped Camellia petals
    for k in range(6):
        deg = k * 60.0 + 30.0
        parts.append(_make_faceted_petal_ribbon(0.0, 0.0, length=23.0, width=15.0, ang_deg=deg, z_foot=3.4, z_peak=9.8, z_base=0.0))
    # Clustered stamen pearl crown & central ruby diamond bud
    parts.append(make_domed_bead_mm(0.0, 0.0, 6.4, 6.4, z_base=2.0, z_foot=6.8, z_peak=11.4, n_ang=32, n_rad=10))
    for k in range(8):
        a = math.radians(k * 45.0)
        parts.append(make_domed_bead_mm(8.6 * math.cos(a), 8.6 * math.sin(a), 2.6, 2.6, z_base=2.5, z_foot=6.4, z_peak=9.6, n_ang=18, n_rad=7))
    m = clip_flat_back_mm(union_all(parts))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, -18.0), (0.0, 18.0)])


def c010_h02_curved_thorny_corset_clasp() -> mf.Manifold:
    """Waist-contoured Camellya thorny-briar symmetrical corset buckle plate with 8 sharp thorns & camellia gem."""
    xs = np.linspace(-52.0, 52.0, 15)
    y_up = 11.0 * np.cos(0.5 * math.pi * xs / 52.0) + 4.0
    y_lo = -11.0 * np.cos(0.5 * math.pi * xs / 52.0) - 4.0
    v_up = build_sculpted_ribbon_mm(np.column_stack([xs, y_up - 3.4]), np.column_stack([xs, y_up + 3.4]), prof_baroque_keel(1.8, 6.2, sharpness=0.68), n_s=72, n_u=22, z_base=-1.0)
    v_lo = build_sculpted_ribbon_mm(np.column_stack([xs, y_lo - 3.4]), np.column_stack([xs, y_lo + 3.4]), prof_baroque_keel(1.8, 6.2, sharpness=0.68), n_s=72, n_u=22, z_base=-1.0)
    # 8 sharp alternating thorns + cross-briar struts tying upper & lower vines!
    r_parts = [
        _beveled_bar_2d((24.0, -12.0), (32.0, 11.0), width=4.0, z_thick=5.2, bevel=0.7),
        _beveled_bar_2d((46.0, -5.0), (48.0, 5.0), width=4.6, z_thick=5.2, bevel=0.7),
    ]
    for tx, ty, deg in [(20.0, 14.0, 58.0), (38.0, 9.0, 42.0), (20.0, -14.0, -58.0), (38.0, -9.0, -42.0)]:
        r_parts.append(_faceted_radial_spike(0.0, 13.5, deg, base_half_w=3.4, z_thick=5.0, z_peak=6.6).translate([tx, ty, 0.0]))
    # Central faceted camellia-diamond bezel & gem
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 15.0, 18.0, 10.8, 13.2, 6.2, 7.8, z_base=-1.0, z_skirt=2.6, z_ridge=8.2, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 7.6, z_base=2.4, z_girdle=6.2, z_apex=9.8)
    flat = clip_flat_back_mm(v_up + v_lo + mirror_x_union(union_all(r_parts)) + bez + gem)
    bridges = [(-38.0, 0.0, 14.0, 3.0, 9.4, "x"), (38.0, 0.0, 14.0, 3.0, 9.4, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=96.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c010_h03_camellia_rosette_hairpin() -> mf.Manifold:
    """Curved Camellya 6-petal camellia rosette hairpin framed by twin thorny foliage leaves & rear MW_66 clip bridge."""
    parts = []
    for k in range(6):
        parts.append(_make_faceted_petal_ribbon(0.0, 0.0, length=24.0, width=15.0, ang_deg=k * 60.0, z_foot=2.0, z_peak=7.2, z_base=-1.0))
        parts.append(_make_faceted_petal_ribbon(0.0, 0.0, length=15.0, width=10.5, ang_deg=k * 60.0 + 30.0, z_foot=3.2, z_peak=8.8, z_base=0.0))
    # Twin extended barbed foliage leaves flaring to ±40 mm
    lf_r = build_laurel_leaf_blade(length_mm=30.0, width_mm=12.5, z_peak=5.6).rotate([0.0, 0.0, -78.0]).translate([12.0, -2.0, 0.0])
    th_r = _faceted_radial_spike(18.0, 34.0, 26.0, base_half_w=3.6, z_thick=4.8, z_peak=6.4)
    parts.append(mirror_x_union(lf_r + th_r))
    parts.append(make_domed_bead_mm(0.0, 0.0, 5.2, 5.2, z_base=2.0, z_foot=6.0, z_peak=10.0, n_ang=28, n_rad=9))
    flat = clip_flat_back_mm(union_all(parts))
    bridges = [(0.0, 0.0, 10.4, 2.6, 9.0, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=76.0, r_vert=126.0, bridges=bridges, max_edge_mm=2.0)


def c010_p01_chain_link_drop() -> mf.Manifold:
    p_in, p_out = _circle_ring_pts(13.5, 19.0, n=48, ry_scale=0.48)
    link = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(1.6, 5.4, sharpness=0.62), n_u=18, z_base=0.0).rotate([0.0, 0.0, 90.0])
    th = mirror_x_union(_faceted_radial_spike(6.0, 15.0, 0.0, base_half_w=3.0, z_thick=4.6, z_peak=5.8))
    return clip_flat_back(link + th, z_min=0.0)


def c010_p02_choker_stud() -> mf.Manifold:
    m = motif_rosette_flower_clasp(dia_mm=26.0, n_petals=6, z_top=5.2, mount="magnet_stitch")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 4.4, z_base=2.4, z_girdle=5.0, z_apex=7.4)
    return clip_flat_back(m + gem, z_min=0.0)


def c010_p03_boot_clasp() -> mf.Manifold:
    b = motif_belt_buckle_frame(w_mm=44.0, h_mm=30.0, style="diamond", z_top=5.6)
    st = make_domed_bead_mm(0.0, 13.5, 2.6, 2.6, z_base=1.0, z_foot=4.8, z_peak=6.8, n_ang=18, n_rad=6) + make_domed_bead_mm(0.0, -13.5, 2.6, 2.6, z_base=1.0, z_foot=4.8, z_peak=6.8, n_ang=18, n_rad=6)
    return clip_flat_back(b + st, z_min=0.0)


def c010_h04_curved_thorny_wrist_cuff() -> mf.Manifold:
    """Curved Camellya thorny vine & blossom forearm/wrist cuff with 6 briar thorns, camellia hub & twin elastic bridges."""
    xs = np.linspace(-44.0, 44.0, 15)
    b1 = build_sculpted_ribbon_mm(np.column_stack([xs, 3.6 * np.cos(xs / 14.0) + 5.5]), np.column_stack([xs, 3.6 * np.cos(xs / 14.0) + 11.5]), prof_baroque_keel(1.8, 5.8, sharpness=0.66), n_s=64, n_u=20, z_base=-1.15)
    b2 = build_sculpted_ribbon_mm(np.column_stack([xs, -3.6 * np.cos(xs / 14.0) - 11.5]), np.column_stack([xs, -3.6 * np.cos(xs / 14.0) - 5.5]), prof_baroque_keel(1.8, 5.8, sharpness=0.66), n_s=64, n_u=20, z_base=-1.25)
    thorns = mirror_x_union(
        _faceted_radial_spike(0.0, 12.0, 62.0, base_half_w=3.2, z_thick=5.8, z_peak=6.6, z_base=-1.0).translate([22.0, 8.0, 0.0])
        + _faceted_radial_spike(0.0, 12.0, -62.0, base_half_w=3.2, z_thick=5.8, z_peak=6.6, z_base=-1.0).translate([22.0, -8.0, 0.0])
        + _beveled_bar_2d((38.0, -10.0), (38.0, 10.0), width=5.4, z_thick=6.4, bevel=0.8, z_base=-1.05)
    )
    blossom = union_all([_make_faceted_petal_ribbon(0.0, 0.0, length=16.5, width=10.5, ang_deg=k * 60.0 + 30.0, z_foot=2.0, z_peak=7.6, z_base=-0.9) for k in range(6)])
    core = make_domed_bead_mm(0.0, 0.0, 4.8, 4.8, z_base=2.0, z_foot=6.0, z_peak=9.4, n_ang=26, n_rad=9)
    flat = clip_flat_back_mm(b1 + b2 + thorns + blossom + core)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=38.0, r_vert=None, bridges=[(-34.0, 0.0, 14.0, 3.0, 9.0, "x"), (34.0, 0.0, 14.0, 3.0, 9.0, "x")], max_edge_mm=1.9)


def c010_p04_thigh_garter_medallion() -> mf.Manifold:
    b = motif_rosette_flower_clasp(dia_mm=40.0, n_petals=6, z_top=6.2, mount="magnet_stitch")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.6, 5.6, z_base=2.5, z_girdle=5.8, z_apex=8.4)
    return clip_flat_back(b + gem, z_min=0.0)


def c010_p05_curved_briar_boot_arch() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 24.0), (18.0, 18.0), (36.0, 6.0), (34.0, -16.0), (0.0, -22.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.4, z_recess=3.8)
    ros = motif_rosette_flower_clasp(dia_mm=26.0, n_petals=6, z_top=7.6, mount="none")
    th = mirror_x_union(_faceted_radial_spike(14.0, 28.0, 18.0, base_half_w=3.2, z_thick=5.8, z_peak=7.2))
    return _curved_wrap_with_clean_bridges(pl + ros + th, r_horiz=46.0, r_vert=None, bridges=[(-24.0, -2.0, 14.0, 2.8, 9.0, "x"), (24.0, -2.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


# ===========================================================================
# C011 — JINHSI
# ===========================================================================
def c011_h01_curved_magistrate_hair_crown() -> mf.Manifold:
    """Curved Jinzhou Magistrate hair-crown (imperial guan diadem) with stepped cloud arches, Loong-crest spire & jade gem."""
    half_w = 60.0
    xs = np.linspace(-half_w, half_w, 15)
    ys = 9.0 * np.cos(0.5 * math.pi * xs / half_w)
    hw = 4.8 - 1.2 * np.abs(xs / half_w)
    band = build_sculpted_ribbon_mm(
        np.column_stack([xs, ys - hw]), np.column_stack([xs, ys + hw]),
        prof_concave_fluted_band(1.8, 5.4, 5.6, 4.0), n_s=88, n_u=24, z_base=-1.0, name="jin_band",
    )
    # Sweeping imperial Huanglong cloud arches rising on both sides + connecting struts into brow band
    vol_mid = _make_cloud_scroll_pair(7.0, 9.0, 42.0, 25.0, z_foot=1.8, z_peak=6.4, z_base=-1.0)
    v_struts = mirror_x_union(
        _beveled_bar_2d((22.0, 7.5), (24.0, 21.0), width=4.0, z_thick=5.0, bevel=0.7)
        + _beveled_bar_2d((39.0, 4.5), (41.0, 18.0), width=3.8, z_thick=4.8, bevel=0.65)
    )
    # Twin regal sweeping Loong-horn crest spires framing center jade tablet!
    lh_L = np.array([[5.5, 11.0], [11.0, 28.0], [19.0, 46.0], [12.0, 56.0]])
    lh_R = np.array([[10.5, 10.0], [16.5, 26.0], [24.0, 45.5], [14.0, 57.5]])
    loong_horns = mirror_x_union(build_sculpted_ribbon_mm(lh_L, lh_R, prof_acanthus_blade(1.8, 1.8, lambda s: 6.8 * (1.0 - 0.30 * s), 0.45), n_s=52, n_u=22, z_base=-1.0))
    # Towering central imperial lotus-jade spire & celadon gem bezel
    spire = make_orthogonal_4pt_star_mm(0.0, 32.0, 14.0, 26.0, 22.0, 5.2, 5.2, z_base=-1.0, z_skirt=2.4, z_valley=5.4, z_apex=8.8)
    bez = make_beveled_diamond_bezel_mm(0.0, 24.0, 9.2, 13.4, 6.6, 9.6, 3.8, 5.6, z_base=-1.0, z_skirt=2.6, z_ridge=7.2, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 24.0, 3.6, 5.4, z_base=2.4, z_girdle=5.8, z_apex=9.0)
    # Imperial pearl row along lower brow band
    pearls = union_all([
        make_domed_bead_mm(px, 9.0 * math.cos(0.5 * math.pi * px / half_w) - 2.2, 2.5, 2.5, z_base=0.0, z_foot=2.6, z_peak=6.0, n_ang=20, n_rad=8)
        for px in (-38.0, -19.0, 0.0, 19.0, 38.0)
    ])
    flat = clip_flat_back_mm(band + vol_mid + v_struts + loong_horns + spire + bez + gem + pearls)
    bridges = [(0.0, 9.0, 10.4, 2.6, 8.8, "y"), (-39.0, 5.0, 10.4, 2.6, 8.8, "y"), (39.0, 5.0, 10.4, 2.6, 8.8, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=74.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.1)


def c011_h02_cloud_scroll_shoulder_clasp() -> mf.Manifold:
    """Curved Jinzhou cloud-scroll shoulder cloak clasp with coiled C^2 Xiangyun ribbons, celadon cabochon & chain bail."""
    vol_top = _make_cloud_scroll_pair(4.0, 4.0, 36.0, 22.0, z_foot=1.8, z_peak=6.6, z_base=-1.15)
    vol_bot = _make_cloud_scroll_pair(6.0, 4.0, 28.0, 18.0, z_foot=1.8, z_peak=6.0, z_base=-1.35).mirror([0.0, 1.0, 0.0])
    # Central scalloped jade medallion boss (staggered z_base for zero kissing seams!)
    p_in, p_out = _circle_ring_pts(10.0, 14.5, n=52)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(2.0, 6.8, sharpness=0.52), n_u=22, z_base=-1.50)
    cab = make_domed_bead_mm(0.0, 0.0, 10.2, 10.2, z_base=-1.25, z_foot=3.2, z_peak=8.8, n_ang=32, n_rad=11)
    bail = make_jump_ring_eyelet(0.0, -17.5, outer_r=4.6, hole_r=2.1, z_base=-1.05, z_top=4.2)
    flat = clip_flat_back_mm(union_all([vol_top, vol_bot, ring, cab, bail]))
    bridges = [(-22.0, 2.0, 10.4, 2.6, 8.6, "y"), (22.0, 2.0, 10.4, 2.6, 8.6, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=78.0, r_vert=130.0, bridges=bridges, max_edge_mm=2.0)


def c011_h03_faceted_jade_waist_plaque() -> mf.Manifold:
    """Imperial Jinzhou scalloped-diamond celadon jade waist plaque with pierced fretwork & star-jade core."""
    outer = _sym_poly_from_right([
        (0.0, 40.0), (14.0, 32.0), (26.0, 16.0), (28.0, 0.0), (26.0, -16.0), (14.0, -32.0), (0.0, -40.0),
    ])
    frame = _open_beveled_frame_from_poly(outer, frame_w=5.4, z_lip=2.2, z_ridge=7.4, name="jin_plq_fr")
    inner_tab = _beveled_slab_from_poly(outer * 0.86, bevel_in=2.2, z_lip=2.0, z_top=4.8, name="jin_plq_tab")
    # Pierced cloud scroll frame inside plaque + celestial 4-pt jade gem
    vol = _make_cloud_scroll_pair(2.0, 14.0, 16.0, 10.0, z_foot=3.6, z_peak=7.2, z_base=1.0)
    vol_b = vol.mirror([0.0, 1.0, 0.0])
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 17.5, 9.4, 12.8, 5.4, 7.6, z_base=1.0, z_skirt=3.8, z_ridge=9.2, z_groove=5.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 7.4, z_base=3.8, z_girdle=7.4, z_apex=11.4)
    b_top = make_jump_ring_eyelet(0.0, 42.5, outer_r=5.2, hole_r=2.4, z_base=0.0, z_top=4.6)
    b_bot = make_jump_ring_eyelet(0.0, -42.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.2)
    m = clip_flat_back_mm(frame + inner_tab + vol + vol_b + bez + gem + b_top + b_bot)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="y", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-12.0, 0.0), (12.0, 0.0)])


def c011_p01_hollow_bell_drop() -> mf.Manifold:
    bell = motif_bell_ornament(dia_mm=24.0, height_mm=28.0)
    return bell


def c011_p02_collar_frog() -> mf.Manifold:
    vol = _make_cloud_scroll_pair(2.0, 0.0, 17.0, 11.0, z_foot=1.8, z_peak=5.4, z_base=0.0)
    knot = make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=0.0, z_foot=3.0, z_peak=6.6, n_ang=24, n_rad=8)
    return apply_standard_mount(clip_flat_back_mm(vol + knot), "stitch", 38.0, 22.0)


def c011_p03_sleeve_pin() -> mf.Manifold:
    p = motif_faceted_stud_or_button(dia_mm=24.0, shape="clover", z_top=5.2, mount="stitch")
    b = make_domed_bead_mm(0.0, 0.0, 4.0, 4.0, z_base=2.0, z_foot=4.8, z_peak=7.2, n_ang=22, n_rad=7)
    return clip_flat_back(p + b, z_min=0.0)


def c011_h04_curved_sleeve_cuff_cloud_arch() -> mf.Manifold:
    """Curved Jinhsi imperial Xiangyun cloud sleeve/forearm cuff arch with celadon diamond & dual elastic bridges."""
    xs = np.linspace(-46.0, 46.0, 15)
    ys = 6.0 * np.cos(0.5 * math.pi * xs / 46.0)
    band = build_sculpted_ribbon_mm(np.column_stack([xs, ys - 5.0]), np.column_stack([xs, ys + 5.0]), prof_concave_fluted_band(1.8, 5.4, 5.6, 4.0), n_s=68, n_u=22, z_base=-1.0)
    vol = _make_cloud_scroll_pair(6.0, 6.0, 34.0, 18.0, z_foot=1.8, z_peak=6.4, z_base=-1.0)
    struts = mirror_x_union(_beveled_bar_2d((26.0, 4.0), (26.0, 18.0), width=3.8, z_thick=4.8, bevel=0.65))
    bez = make_beveled_diamond_bezel_mm(0.0, 6.0, 12.0, 16.0, 8.6, 11.6, 4.8, 6.8, z_base=-1.0, z_skirt=2.6, z_ridge=8.4, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 6.0, 4.6, 6.6, z_base=2.4, z_girdle=6.4, z_apex=10.0)
    flat = clip_flat_back_mm(band + vol + struts + bez + gem)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=46.0, r_vert=None, bridges=[(-32.0, 3.0, 16.0, 3.0, 9.2, "x"), (32.0, 3.0, 16.0, 3.0, 9.2, "x")], max_edge_mm=2.0)


def c011_p04_imperial_sash_buckle() -> mf.Manifold:
    b = motif_belt_buckle_frame(w_mm=56.0, h_mm=40.0, style="hex", z_top=6.2)
    bar = _beveled_bar_2d((0.0, -18.0), (0.0, 18.0), width=5.6, z_thick=5.8, bevel=0.8)
    cab = make_domed_bead_mm(0.0, 0.0, 6.8, 8.6, z_base=2.0, z_foot=5.2, z_peak=8.6, n_ang=26, n_rad=8)
    return clip_flat_back(b + bar + cab, z_min=0.0)


def c011_p05_curved_boot_cloud_guard() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 24.0), (18.0, 18.0), (36.0, 6.0), (34.0, -16.0), (0.0, -22.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.4, z_recess=3.8)
    cab = make_domed_bead_mm(0.0, 2.0, 7.6, 10.2, z_base=2.0, z_foot=5.2, z_peak=8.8, n_ang=26, n_rad=8)
    vol = _make_cloud_scroll_pair(6.0, -2.0, 22.0, 12.0, z_foot=3.2, z_peak=6.8, z_base=1.0)
    return _curved_wrap_with_clean_bridges(pl + cab + vol, r_horiz=46.0, r_vert=None, bridges=[(-24.0, -2.0, 14.0, 2.8, 9.0, "x"), (24.0, -2.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


def c011_p06_curved_hip_jade_plaque() -> mf.Manifold:
    """Curved Jinhsi imperial hip-drape celadon jade plaque with faceted lotus star & bottom tassel bail."""
    outer = _sym_poly_from_right([(0.0, 28.0), (22.0, 22.0), (36.0, 6.0), (32.0, -18.0), (18.0, -26.0), (0.0, -28.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.6, z_lip=2.0, z_top=6.2, recess_in=6.8, z_recess=4.0)
    st = make_orthogonal_4pt_star_mm(0.0, 2.0, 18.0, 20.0, 18.0, 5.2, 5.2, z_base=2.0, z_skirt=4.6, z_valley=6.4, z_apex=9.4)
    cab = make_domed_bead_mm(0.0, 2.0, 5.2, 6.4, z_base=4.0, z_foot=7.0, z_peak=9.8, n_ang=22, n_rad=7)
    bail = make_jump_ring_eyelet(0.0, -30.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.2)
    return _curved_wrap_with_clean_bridges(pl + st + cab + bail, r_horiz=76.0, r_vert=None, bridges=[(-22.0, 2.0, 14.0, 2.8, 9.0, "x"), (22.0, 2.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


# ===========================================================================
# C012 — ROVER (Male & Female) · Companion Prop: MW_68_Wuthering_Waves_Pangu_Terminal
# ===========================================================================
def c012_h01_tacet_star_asymmetric_clasp() -> mf.Manifold:
    """Iconic Rover asymmetric 5-ray Tacet-star chest clasp with swept carbon wing (+X) & slotted harness bar (-X)."""
    parts = []
    # Iconic asymmetric Wuthering Waves Tacet Resonance Star centerpiece
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, rx_arm=28.0, ry_top=30.0, ry_bot=24.0, vx_val=7.6, vy_val=7.6, z_base=-1.5, z_skirt=2.4, z_valley=5.6, z_apex=10.4)
    parts.append(star)
    # Asymmetric swept blade-wing projecting to +X (up to +48 mm)
    w1_L = np.array([[6.0, 6.0], [22.0, 12.0], [38.0, 19.0], [48.0, 26.0]])
    w1_R = np.array([[8.0, -4.0], [24.0, 2.0], [38.0, 10.0], [45.0, 21.0]])
    w2_L = np.array([[8.0, -4.0], [22.0, -6.0], [36.0, -2.0], [43.0, 4.0]])
    w2_R = np.array([[6.0, -12.0], [18.0, -14.0], [30.0, -10.0], [39.0, -2.0]])
    parts.append(build_sculpted_ribbon_mm(w1_L, w1_R, prof_acanthus_blade(2.0, 2.0, lambda s: 8.0 * (1.0 - 0.35 * s), 0.42), n_s=60, n_u=24, z_base=-1.5, name="rov_w1"))
    parts.append(build_sculpted_ribbon_mm(w2_L, w2_R, prof_baroque_keel(2.0, 6.8, sharpness=0.68), n_s=52, n_u=22, z_base=-1.4, name="rov_w2"))
    # Asymmetric angular techwear harness bar extending to -X (-38 mm) with beveled strap slot & hex bolts!
    hbar = _chamfered_box(36.0, 20.0, 6.8, bevel=1.3, cx=-20.0, cy=0.0, z0=0.0)
    hslot = _beveled_slot_cutter(5.6, 13.0, 0.0, 6.8, flare=0.75, cx=-31.5, cy=0.0)
    parts.append(hbar - hslot)
    parts.append(_hex_bolt_boss(-22.0, 5.5, 2.0, 4.0, 7.6))
    parts.append(_hex_bolt_boss(-22.0, -5.5, 2.0, 4.0, 7.6))
    # Deep V-groove golden Tacet bezel & proud faceted core crystal
    parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 12.0, 14.5, 8.6, 10.5, 4.8, 6.2, z_base=-1.2, z_skirt=3.2, z_ridge=9.8, z_groove=5.4))
    parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 6.0, z_base=3.4, z_girdle=7.2, z_apex=11.8))
    m = clip_flat_back_mm(union_all(parts))
    return add_flat_brooch_rig_mm(m, brooch_xy=(-2.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(20.0, 2.0), (-16.0, 0.0)])


def c012_h02_curved_shoulder_buckle_plate() -> mf.Manifold:
    """Curved Rover tactical shoulder-strap armor buckle plate with dual chevron channels, hex bolts & 22mm strap bridges."""
    hw, hh = 48.0, 24.0
    outer = _sym_poly_from_right([
        (0.0, hh + 5.0), (26.0, hh), (hw, 14.0), (hw, -14.0), (26.0, -hh), (0.0, -hh - 5.0),
    ])
    shell = _beveled_polygon_prism(outer, z_thick=6.8, bevel=1.7, z_base=0.0, name="rov_sh_base")
    # Recessed twin tactical chevron channels on L & R flanks
    ch_r = _beveled_polygon_prism(np.array([[14.0, 11.0], [26.0, 11.0], [34.0, 0.0], [26.0, -11.0], [14.0, -11.0], [22.0, 0.0]]), z_thick=3.2, bevel=0.5, z_base=5.0)
    # Central Tacet-star beveled armor boss + 4 corner hex bolts
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 15.0, 19.0, 19.0, 5.2, 5.2, z_base=1.0, z_skirt=4.0, z_valley=6.8, z_apex=10.2)
    bolts = mirror_x_union(_hex_bolt_boss(39.0, 9.5, 2.2, 3.5, 7.6) + _hex_bolt_boss(39.0, -9.5, 2.2, 3.5, 7.6))
    flat = clip_flat_back_mm((shell - mirror_x_union(ch_r)) + star + bolts)
    bridges = [(-34.0, 0.0, 22.0, 3.4, 9.6, "x"), (34.0, 0.0, 22.0, 3.4, 9.6, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=72.0, r_vert=124.0, bridges=bridges, max_edge_mm=2.0)


def c012_h03_geometric_waist_belt_buckle() -> mf.Manifold:
    """Precision chamfered hexagonal-chevron Rover waist belt buckle with twin 30mm webbing slots, fluted rail & Tacet star."""
    hw, hh = 42.0, 26.0
    pts = [
        (-hw + 8.0, -hh), (hw - 8.0, -hh), (hw, -12.0), (hw, 12.0),
        (hw - 8.0, hh), (-hw + 8.0, hh), (-hw, 12.0), (-hw, -12.0),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=8.0)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - 8.0) < 0.05), length=1.4)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.45)
        except Exception:
            pass
    body = build123d_to_manifold(bp, tolerance=0.04, angular_tolerance=0.12, name="rov_bkl")
    s_l = _beveled_slot_cutter(6.6, 30.0, 0.0, 8.0, flare=0.9, cx=-29.0, cy=0.0)
    s_r = _beveled_slot_cutter(6.6, 30.0, 0.0, 8.0, flare=0.9, cx=29.0, cy=0.0)
    bay = _chamfered_box(38.0, 34.0, 2.4, bevel=0.6, cx=0.0, cy=0.0, z0=6.2)
    # Sculpted C^2 fluted framing bezel ring + Tacet star + faceted center gem!
    p_in, p_out = _circle_ring_pts(11.5, 15.2, n=64)
    t_ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(4.6, 8.6, 8.8, 6.8), n_u=22, z_base=3.0)
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 17.5, 15.5, 15.5, 4.8, 4.8, z_base=4.0, z_skirt=6.6, z_valley=8.2, z_apex=11.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 5.2, z_base=5.0, z_girdle=9.2, z_apex=12.0)
    bolts = union_all([_hex_bolt_boss(sx * 19.0, sy * 17.5, 2.1, 5.0, 8.6) for sx in (-1, 1) for sy in (-1, 1)])
    pips = union_all([make_domed_bead_mm(sx * 36.5, sy * 9.0, 2.0, 2.0, z_base=5.0, z_foot=7.8, z_peak=9.2, n_ang=18, n_rad=6) for sx in (-1, 1) for sy in (-1, 1)])
    m = clip_flat_back_mm((body - (s_l + s_r + bay)) + t_ring + star + gem + bolts + pips)
    return add_flat_brooch_rig_mm(m, magnets_xy=[(0.0, 0.0, 8.2)])


def c012_p01_boot_chevron_plate() -> mf.Manifold:
    """Curved Rover boot-vamp V-chevron armor plate with central faceted ridge & rear bridge."""
    outer = _sym_poly_from_right([(0.0, 4.0), (14.0, 20.0), (24.0, 14.0), (0.0, -20.0)])
    base = _beveled_slab_from_poly(outer, bevel_in=2.4, z_lip=1.8, z_top=5.2, name="rov_boot_ch")
    gem = make_faceted_diamond_gem_mm(0.0, -4.0, 4.6, 8.2, z_base=2.0, z_girdle=5.0, z_apex=7.4)
    flat = clip_flat_back_mm(base + gem)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=36.0, r_vert=None, bridges=[(0.0, -6.0, 10.4, 2.6, 8.4, "y")], max_edge_mm=2.0)


def c012_p02_collar_tip() -> mf.Manifold:
    return motif_collar_tip_spear(w_mm=26.0, h_mm=34.0, with_clip_slot=True)


def c012_p03_collar_clip() -> mf.Manifold:
    return _build_ergonomic_collar_pinch_clip()


def c012_p04_strap_keeper() -> mf.Manifold:
    return _make_strap_keeper(w_mm=28.0, h_mm=13.5, z_top=5.8, style="tech")


def c012_h04_curved_tacet_forearm_bracer() -> mf.Manifold:
    """Curved Rover swept asymmetrical split-chevron Tacet forearm vambrace with recessed diamond soundwave slot."""
    # Long sleek asymmetric full-forearm vambrace silhouette (~58mm wide x 140mm tall along forearm axis!)
    outer = _ensure_ccw(np.array([
        [5.0, 70.0], [25.0, 54.0], [30.0, 18.0], [25.0, -32.0],
        [9.0, -70.0], [-4.0, -50.0], [-14.0, -62.0], [-25.0, -24.0],
        [-28.0, 20.0], [-19.0, 48.0],
    ], dtype=np.float64))
    plate = _beveled_polygon_prism(outer, z_thick=7.0, bevel=1.8, z_base=-1.2, name="rov_vambrace")
    # Recessed & pierced beveled diamond soundwave window in upper-center plate!
    win_outer = _ensure_ccw(np.array([[0.0, 38.0], [14.0, 14.0], [0.0, -10.0], [-14.0, 14.0]], dtype=np.float64))
    win_hole = _beveled_polygon_prism(win_outer * 0.70 + np.array([0.0, 4.2]), z_thick=14.0, bevel=0.0, z_base=-4.0)
    win_rim = _open_beveled_frame_from_poly(win_outer, frame_w=4.2, z_lip=3.8, z_ridge=8.4)
    # 3 crisp Tacet soundwave pulse bars spanning horizontally across the diamond slot!
    wave_bars = union_all([
        _beveled_bar_2d((-11.0, 21.0), (11.0, 21.0), width=2.8, z_thick=6.4, bevel=0.5, z_base=0.0),
        _beveled_bar_2d((-13.0, 14.0), (13.0, 14.0), width=3.4, z_thick=7.2, bevel=0.6, z_base=0.0),
        _beveled_bar_2d((-11.0, 7.0), (11.0, 7.0), width=2.8, z_thick=6.4, bevel=0.5, z_base=0.0),
    ])
    # Swept asymmetrical sculpted C^2 split-chevron keel blade + flanking soundwave rib
    k1_L = np.array([[-23.0, 24.0], [-7.0, -10.0], [5.0, -44.0], [9.0, -64.0]])
    k1_R = np.array([[-15.0, 22.0], [1.0, -14.0], [12.0, -44.0], [13.0, -58.0]])
    k2_L = np.array([[22.0, 46.0], [19.0, 12.0], [12.0, -22.0], [5.0, -40.0]])
    k2_R = np.array([[27.0, 38.0], [25.0, 8.0], [18.0, -24.0], [11.0, -42.0]])
    keels = (
        build_sculpted_ribbon_mm(k1_L, k1_R, prof_acanthus_blade(2.8, 2.8, lambda s: 9.8 - 2.0 * s, 0.44), n_s=60, n_u=22, z_base=-1.05)
        + build_sculpted_ribbon_mm(k2_L, k2_R, prof_baroque_keel(2.6, 8.8, sharpness=0.70), n_s=56, n_u=20, z_base=-1.10)
    )
    gem = make_faceted_diamond_gem_mm(0.0, 14.0, 4.2, 6.8, z_base=2.2, z_girdle=7.0, z_apex=10.6)
    bolts = union_all([
        _hex_bolt_boss(19.0, 46.0, 2.1, 4.0, 8.0),
        _hex_bolt_boss(-16.0, 38.0, 2.1, 4.0, 8.0),
        _hex_bolt_boss(17.0, -28.0, 2.1, 4.0, 8.0),
        _hex_bolt_boss(-17.0, -22.0, 2.1, 4.0, 8.0),
    ])
    flat = clip_flat_back_mm((plate - win_hole) + win_rim + wave_bars + keels + gem + bolts)
    bridges = [(-18.0, -18.0, 18.0, 3.2, 9.4, "x"), (18.0, -18.0, 18.0, 3.2, 9.4, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=40.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c012_p05_curved_thigh_harness_plate() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 24.0), (24.0, 20.0), (38.0, 10.0), (38.0, -10.0), (24.0, -20.0), (0.0, -24.0)])
    pl = _beveled_polygon_prism(outer, z_thick=6.2, bevel=1.5, z_base=0.0)
    st = make_orthogonal_4pt_star_mm(0.0, 0.0, 16.0, 14.0, 14.0, 4.6, 4.6, z_base=2.0, z_skirt=5.0, z_valley=6.8, z_apex=9.4)
    bolts = mirror_x_union(_hex_bolt_boss(28.0, 8.0, 2.1, 3.5, 7.2) + _hex_bolt_boss(28.0, -8.0, 2.1, 3.5, 7.2))
    return _curved_wrap_with_clean_bridges(pl + st + bolts, r_horiz=78.0, r_vert=None, bridges=[(-26.0, 0.0, 18.0, 3.2, 9.2, "x"), (26.0, 0.0, 18.0, 3.2, 9.2, "x")], max_edge_mm=2.0)


# ===========================================================================
# C013 — IUNO
# ===========================================================================
def c013_h01_curved_crescent_moon_tiara() -> mf.Manifold:
    """Curved Iuno 3-tier lunar filigree crescent-moon tiara crown built on `build_crescent_moon_tiara` + bespoke temple bays."""
    return build_crescent_moon_tiara(arc_w_mm=128.0, crescent_dia_mm=44.0, n_tiers=3, r_horiz=76.0, with_rig=True)


def c013_h02_lunar_scroll_chest_medallion() -> mf.Manifold:
    """Ornate Iuno Greco-Rinascita circular crescent-and-wave lunar chest medallion with 8-point star & drop finial."""
    p_in, p_out = _circle_ring_pts(24.0, 31.0, n=84)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_concave_fluted_band(2.0, 7.2, 7.4, 5.0), n_u=26, z_base=-1.5)
    # Sculpted upward-cradling C^2 faceted crescent moon nestled inside outer ring!
    ang_c = np.linspace(math.radians(-120.0), math.radians(120.0), 13)
    L_m, R_m = [], []
    for a in ang_c:
        s = abs(a) / math.radians(120.0)
        hw_m = 5.4 * (1.0 - 0.76 * (s ** 1.5)) + 1.0
        th = -0.5 * math.pi + a
        ca, sa = math.cos(th), math.sin(th)
        L_m.append([(17.0 - hw_m) * ca, (17.0 - hw_m) * sa])
        R_m.append([(17.0 + hw_m) * ca, (17.0 + hw_m) * sa])
    cresc = build_sculpted_ribbon_mm(L_m, R_m, prof_baroque_keel(2.0, lambda s: 6.2 + 2.8 * math.sin(s * math.pi), sharpness=0.72), n_s=64, n_u=24, z_base=-1.4)
    # 8-point lunar star suspended inside crescent + cardinal struts tying crescent to ring
    star = make_radial_star_mm(0.0, 4.0, 8, 14.5, 9.5, 4.8, z_base=-1.2, z_skirt=2.8, z_valley=5.8, z_apex=10.6)
    struts = [
        _beveled_bar_2d((0.0, -28.0), (0.0, 28.0), width=4.4, z_thick=5.8, bevel=0.8),
        _beveled_bar_2d((-28.0, 0.0), (28.0, 0.0), width=4.0, z_thick=5.4, bevel=0.7),
    ]
    # 12 lunar orbital beads around outer ring + cascading bottom teardrop jewel
    beads = [make_domed_bead_mm(27.5 * math.cos(math.radians(k * 30.0)), 27.5 * math.sin(math.radians(k * 30.0)), 2.4, 2.4, z_base=0.0, z_foot=5.2, z_peak=8.4, n_ang=18, n_rad=7) for k in range(12)]
    drop = make_faceted_diamond_gem_mm(0.0, -39.0, 5.4, 11.0, z_base=-1.0, z_girdle=4.6, z_apex=8.0)
    m = clip_flat_back_mm(union_all([ring, cresc, star, drop] + struts + beads))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, -22.0)])


def c013_h03_curved_sculpted_bracelet_cuff() -> mf.Manifold:
    """Curved Iuno anatomical forearm/wrist sculpted lunar cuff bangle with twin scroll rails & crescent gem."""
    half_w = 50.0
    xs = np.linspace(-half_w, half_w, 15)
    top_r = build_sculpted_ribbon_mm(np.column_stack([xs, np.full_like(xs, 11.0)]), np.column_stack([xs, np.full_like(xs, 18.0)]), prof_concave_fluted_band(1.8, 5.4, 5.6, 4.0), n_s=64, n_u=20, z_base=-1.15)
    bot_r = build_sculpted_ribbon_mm(np.column_stack([xs, np.full_like(xs, -18.0)]), np.column_stack([xs, np.full_like(xs, -11.0)]), prof_concave_fluted_band(1.8, 5.4, 5.6, 4.0), n_s=64, n_u=20, z_base=-1.25)
    # Sweeping Greco-Roman S-wave filigree lattice (strictly monotonic X & non-crossing Y offsets!)
    sw_x = np.array([8.0, 18.0, 28.0, 38.0, 47.0])
    sw_y = np.array([-13.0, -4.0, 9.0, 12.0, 0.0])
    sw_L = np.column_stack([sw_x, sw_y - 2.8])
    sw_R = np.column_stack([sw_x, sw_y + 2.8])
    wave = mirror_x_union(
        build_sculpted_ribbon_mm(sw_L, sw_R, prof_baroque_keel(1.8, 5.8, sharpness=0.58), n_s=48, n_u=20, z_base=-1.40)
        + _beveled_bar_2d((46.5, -15.0), (46.5, 15.0), width=5.8, z_thick=6.8, bevel=0.8, z_base=-1.55)
    )
    # Center faceted lunar diamond & flanking star pearls
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.5, 19.0, 10.6, 14.2, 6.2, 8.6, z_base=-1.65, z_skirt=2.6, z_ridge=8.2, z_groove=4.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.0, 8.4, z_base=2.4, z_girdle=6.2, z_apex=9.8)
    stars = mirror_x_union(make_orthogonal_4pt_star_mm(25.0, 0.0, 7.5, 9.0, 9.0, 2.6, 2.6, z_base=-1.05, z_skirt=2.2, z_valley=4.6, z_apex=7.4))
    flat = clip_flat_back_mm(union_all([top_r, bot_r, wave, bez, gem, stars]))
    bridges = [(-38.0, 0.0, 16.0, 3.0, 9.0, "x"), (38.0, 0.0, 16.0, 3.0, 9.0, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=36.0, r_vert=None, bridges=bridges, max_edge_mm=1.9)


def c013_p01_lunar_dress_clasp() -> mf.Manifold:
    """Gold hanging lunar skirt-hem medallion seen on Iuno's blue pleated skirt."""
    p_in, p_out = _circle_ring_pts(10.0, 14.5, n=48)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(1.6, 5.2, sharpness=0.55), n_u=18, z_base=0.0)
    disc = mf.Manifold.cylinder(3.8, 11.2, 11.2, circular_segments=44)
    st = make_radial_star_mm(0.0, 0.0, 6, 9.5, 6.5, 3.4, z_base=2.0, z_skirt=3.8, z_valley=4.8, z_apex=6.6)
    eye = make_jump_ring_eyelet(0.0, 16.5, outer_r=3.8, hole_r=1.7, z_base=0.0, z_top=3.6)
    return apply_standard_mount(clip_flat_back_mm(ring + disc + st + eye), "stitch", 29.0, 34.0)


def c013_p02_crescent_hairpin() -> mf.Manifold:
    ang = np.linspace(math.radians(-115.0), math.radians(115.0), 11)
    Lc, Rc = [], []
    for a in ang:
        s = abs(a) / math.radians(115.0)
        hw = 3.8 * (1.0 - 0.72 * (s ** 1.5)) + 0.9
        th = -0.5 * math.pi + a
        Lc.append([(14.0 - hw) * math.cos(th), (14.0 - hw) * math.sin(th)])
        Rc.append([(14.0 + hw) * math.cos(th), (14.0 + hw) * math.sin(th)])
    cr = build_sculpted_ribbon_mm(Lc, Rc, prof_baroque_keel(1.8, 5.8, sharpness=0.68), n_s=48, n_u=18, z_base=0.0)
    st = make_orthogonal_4pt_star_mm(0.0, 2.0, 7.0, 9.0, 9.0, 2.4, 2.4, z_base=0.0, z_skirt=2.0, z_valley=4.2, z_apex=6.6)
    bar = _beveled_bar_2d((0.0, -14.0), (0.0, 2.0), width=4.2, z_thick=4.6, bevel=0.65)
    return apply_standard_mount(clip_flat_back_mm(cr + st + bar), "hair_clip", 32.0, 30.0, cy_hint=-8.0)


def c013_p03_star_stud() -> mf.Manifold:
    st = make_radial_star_mm(0.0, 0.0, 6, 12.0, 8.8, 4.4, z_base=0.0, z_skirt=2.0, z_valley=3.8, z_apex=6.0)
    p = make_domed_bead_mm(0.0, 0.0, 3.2, 3.2, z_base=2.2, z_foot=4.8, z_peak=7.2, n_ang=22, n_rad=7)
    return apply_standard_mount(clip_flat_back_mm(st + p), "stitch", 24.0, 24.0)


def c013_h04_curved_lunar_shoulder_clasp() -> mf.Manifold:
    """Curved Iuno Greco-Roman temple laurel & crescent shoulder toga clasp with twin cloak-pin bridges."""
    xs = np.linspace(-44.0, 44.0, 15)
    ys = 6.0 * np.cos(0.5 * math.pi * xs / 44.0)
    band = build_sculpted_ribbon_mm(np.column_stack([xs, ys - 4.4]), np.column_stack([xs, ys + 4.4]), prof_concave_fluted_band(1.8, 5.2, 5.4, 3.8), n_s=64, n_u=20, z_base=-1.0)
    lf = build_laurel_leaf_blade(length_mm=24.0, width_mm=10.5, z_peak=5.6)
    fol = mirror_x_union(lf.rotate([0.0, 0.0, -56.0]).translate([14.0, 6.0, 0.0]) + lf.scale([0.85, 0.85, 0.95]).rotate([0.0, 0.0, -108.0]).translate([18.0, 2.0, 0.0]))
    ang = np.linspace(math.radians(-115.0), math.radians(115.0), 11)
    Lc, Rc = [], []
    for a in ang:
        s = abs(a) / math.radians(115.0)
        hw = 3.8 * (1.0 - 0.72 * (s ** 1.5)) + 0.9
        th = -0.5 * math.pi + a
        Lc.append([(14.0 - hw) * math.cos(th), 14.0 + (14.0 - hw) * math.sin(th)])
        Rc.append([(14.0 + hw) * math.cos(th), 14.0 + (14.0 + hw) * math.sin(th)])
    cresc = build_sculpted_ribbon_mm(Lc, Rc, prof_baroque_keel(1.8, 6.8, sharpness=0.68), n_s=48, n_u=20, z_base=-1.0)
    star = make_orthogonal_4pt_star_mm(0.0, 16.0, 8.0, 10.5, 9.5, 2.8, 2.8, z_base=-0.8, z_skirt=2.2, z_valley=4.8, z_apex=8.2)
    bar = _beveled_bar_2d((0.0, 4.0), (0.0, 16.0), width=4.6, z_thick=5.0, bevel=0.7)
    flat = clip_flat_back_mm(band + fol + cresc + star + bar)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=76.0, r_vert=128.0, bridges=[(-26.0, 3.0, 10.4, 2.6, 8.6, "y"), (26.0, 3.0, 10.4, 2.6, 8.6, "y")], max_edge_mm=2.0)


def c013_p04_laurel_belt_buckle() -> mf.Manifold:
    p_in, p_out = _circle_ring_pts(15.0, 22.0, n=56, ry_scale=0.72)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(1.8, 6.2, sharpness=0.52), n_u=20, z_base=0.0)
    bar = _beveled_bar_2d((0.0, -16.0), (0.0, 16.0), width=5.2, z_thick=5.6, bevel=0.8)
    st = make_radial_star_mm(0.0, 0.0, 6, 9.0, 6.4, 3.4, z_base=1.5, z_skirt=4.4, z_valley=5.6, z_apex=8.0)
    return clip_flat_back_mm(ring + bar + st)


def c013_p05_curved_sandal_crest() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 22.0), (18.0, 16.0), (35.0, 4.0), (32.0, -14.0), (0.0, -20.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.2, z_lip=1.8, z_top=5.6, recess_in=6.0, z_recess=3.6)
    st = make_radial_star_mm(0.0, 0.0, 8, 15.0, 10.5, 5.0, z_base=2.0, z_skirt=4.2, z_valley=5.8, z_apex=8.6)
    return _curved_wrap_with_clean_bridges(pl + st, r_horiz=38.0, r_vert=None, bridges=[(-22.0, -2.0, 12.0, 2.8, 8.8, "x"), (22.0, -2.0, 12.0, 2.8, 8.8, "x")], max_edge_mm=2.0)


def c013_p06_curved_lunar_waist_drape_crest() -> mf.Manifold:
    """Curved Iuno Septimont waist-drape medallion crest with fluted lunar disc, 6-pt star & pendant bail."""
    outer = _sym_poly_from_right([(0.0, 28.0), (24.0, 20.0), (36.0, 4.0), (32.0, -18.0), (18.0, -26.0), (0.0, -28.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=6.0, recess_in=6.4, z_recess=3.8)
    p_in, p_out = _circle_ring_pts(11.0, 15.6, n=52)
    ring = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(2.8, 7.6, sharpness=0.55), n_u=18, z_base=1.5)
    st = make_radial_star_mm(0.0, 0.0, 6, 13.0, 8.6, 4.4, z_base=2.0, z_skirt=4.6, z_valley=6.4, z_apex=9.4)
    bail = make_jump_ring_eyelet(0.0, -30.5, outer_r=4.6, hole_r=2.0, z_base=0.0, z_top=4.2)
    return _curved_wrap_with_clean_bridges(pl + ring + st + bail, r_horiz=76.0, r_vert=None, bridges=[(-22.0, 0.0, 14.0, 2.8, 9.0, "x"), (22.0, 0.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


# ===========================================================================
# C014 — CHISA
# ===========================================================================
def c014_h01_folded_ribbon_collar_crest() -> mf.Manifold:
    """Chisa crisp origami-faceted folded sailor-collar geometric ribbon crest with stepped steel center buckle."""
    # Upper & lower sharp pleated folded-ribbon wings (Right -> mirrored L/R)
    uL = np.array([[4.0, 4.0], [18.0, 12.0], [34.0, 18.0], [42.0, 12.0]])
    uR = np.array([[4.0, -4.0], [20.0, 0.0], [36.0, 4.0], [40.0, 0.0]])
    lL = np.array([[4.0, -2.0], [18.0, -8.0], [32.0, -16.0], [38.0, -26.0]])
    lR = np.array([[4.0, -10.0], [14.0, -18.0], [24.0, -28.0], [28.0, -34.0]])
    wings = mirror_x_union(
        build_sculpted_ribbon_mm(uL, uR, prof_baroque_keel(2.0, 7.6, sharpness=0.76), n_s=56, n_u=24, z_base=-1.4)
        + build_sculpted_ribbon_mm(lL, lR, prof_baroque_keel(2.0, 6.8, sharpness=0.72), n_s=56, n_u=24, z_base=-1.4)
    )
    # Architectural dark-steel stepped center knot buckle + crimson diamond centerpiece
    knot = _chamfered_box(18.0, 22.0, 8.6, bevel=1.6, cx=0.0, cy=0.0, z0=0.0)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.2, 10.6, 5.8, 7.6, 3.4, 4.6, z_base=2.0, z_skirt=5.4, z_ridge=10.2, z_groove=6.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.2, 4.4, z_base=5.0, z_girdle=8.4, z_apex=11.6)
    rivs = mirror_x_union(_hex_bolt_boss(26.0, 8.0, 2.0, 3.0, 8.2))
    m = clip_flat_back_mm(wings + knot + bez + gem + rivs)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=30.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-20.0, 2.0), (20.0, 2.0)])


def c014_h02_faceted_diamond_bow_brooch() -> mf.Manifold:
    """Chisa architectural pierced twin-diamond bow brooch with sculpted C^2 ribbon pleats, swallowtail drops & V-groove gem."""
    # Pierced angular diamond bow loops on L & R
    loop_r = np.array([[4.0, 0.0], [18.0, 18.0], [36.0, 12.0], [34.0, -10.0], [16.0, -14.0]], dtype=np.float64)
    bow = mirror_x_union(_open_beveled_frame_from_poly(loop_r, frame_w=4.8, z_lip=2.2, z_ridge=7.2, name="chi_bow_r"))
    # Sculpted C^2 pleated inner bow ribbon sweeps + corner steel dome rivets
    p_L = np.array([[6.0, 2.0], [18.0, 9.0], [31.0, 7.0], [33.0, 0.0]])
    p_R = np.array([[6.0, -2.0], [18.0, -4.0], [30.0, -5.0], [33.0, -3.0]])
    pleats = mirror_x_union(
        build_sculpted_ribbon_mm(p_L, p_R, prof_concave_fluted_band(2.0, 6.8, 7.0, 4.8), n_s=48, n_u=22, z_base=-1.0)
        + make_domed_bead_mm(34.0, 10.5, 2.4, 2.4, z_base=0.0, z_foot=5.2, z_peak=8.2, n_ang=20, n_rad=7)
        + make_domed_bead_mm(32.5, -9.0, 2.4, 2.4, z_base=0.0, z_foot=5.2, z_peak=8.2, n_ang=20, n_rad=7)
    )
    # Twin sculpted C^2 swallowtail ribbon tail blades below
    t_L = np.array([[4.0, -8.0], [9.0, -20.0], [12.0, -34.0], [16.0, -38.0]])
    t_R = np.array([[13.0, -9.0], [19.0, -19.0], [23.0, -31.0], [21.0, -37.0]])
    tails = mirror_x_union(build_sculpted_ribbon_mm(t_L, t_R, prof_baroque_keel(2.0, 6.4, sharpness=0.70), n_s=48, n_u=22, z_base=-1.0))
    # Central faceted crimson diamond bezel + gem
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 13.0, 16.0, 9.4, 11.6, 5.4, 6.8, z_base=-1.2, z_skirt=3.0, z_ridge=9.6, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 6.6, z_base=3.4, z_girdle=7.2, z_apex=11.6)
    m = clip_flat_back_mm(bow + pleats + tails + bez + gem)
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-16.0, -12.0), (16.0, -12.0)])


def c014_h03_curved_hairband_medallion() -> mf.Manifold:
    """Head-contoured Chisa geometric double-chevron hairband crest with pierced diamond vents & twin MW_66 clip bridges."""
    hw, hh = 46.0, 18.0
    outer = _sym_poly_from_right([
        (0.0, hh + 6.0), (22.0, hh), (hw, 10.0), (hw, -10.0), (22.0, -hh), (0.0, -hh - 6.0),
    ])
    plate = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=6.2, recess_in=6.2, z_recess=4.0, name="chi_hb")
    # Pierced side diamond vent windows + raised chevron frame stripes
    vent_r = _beveled_polygon_prism(np.array([[22.0, 0.0], [31.0, 7.0], [40.0, 0.0], [31.0, -7.0]]), z_thick=12.0, bevel=0.4, z_base=-2.0)
    chev_r = _beveled_bar_2d((12.0, 14.0), (24.0, 0.0), width=4.0, z_thick=7.2, bevel=0.75) + _beveled_bar_2d((24.0, 0.0), (12.0, -14.0), width=4.0, z_thick=7.2, bevel=0.75)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 11.2, 15.0, 8.0, 10.8, 4.6, 6.4, z_base=0.0, z_skirt=3.0, z_ridge=8.4, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.4, 6.2, z_base=2.8, z_girdle=6.4, z_apex=9.8)
    flat = clip_flat_back_mm((plate - mirror_x_union(vent_r)) + mirror_x_union(chev_r) + bez + gem)
    bridges = [(-22.0, 0.0, 10.4, 2.6, 8.6, "y"), (22.0, 0.0, 10.4, 2.6, 8.6, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=78.0, r_vert=128.0, bridges=bridges, max_edge_mm=2.0)


def c014_p01_belt_clasp() -> mf.Manifold:
    return make_tactical_qr_buckle(webbing_w_mm=22.0, style="cobra", z_thick=7.6, part="frame_onepiece")


def c014_p02_geometric_hair_clip() -> mf.Manifold:
    pts = np.array([[-24.0, -5.5], [20.0, -5.5], [26.0, 0.0], [20.0, 5.5], [-24.0, 5.5], [-20.0, 0.0]], dtype=np.float64)
    bar = _beveled_polygon_prism(pts, z_thick=5.4, bevel=1.0, z_base=0.0)
    bez = make_beveled_diamond_bezel_mm(4.0, 0.0, 6.8, 4.8, 5.0, 3.6, 3.2, 2.2, z_base=2.0, z_skirt=4.6, z_ridge=6.6, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(4.0, 0.0, 3.2, 2.2, z_base=2.4, z_girdle=5.2, z_apex=7.2)
    rivs = union_all([
        make_domed_bead_mm(rx, 0.0, 1.9, 1.9, z_base=2.2, z_foot=4.8, z_peak=6.6, n_ang=18, n_rad=6)
        for rx in (-14.0, -6.0, 16.0)
    ])
    return apply_standard_mount(clip_flat_back_mm(bar + bez + gem + rivs), "hair_clip", 50.0, 12.0)


def c014_p03_cuff_stud() -> mf.Manifold:
    ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
    o = np.column_stack([11.5 * np.cos(ang8), 11.5 * np.sin(ang8)])
    base = _beveled_slab_from_poly(o, bevel_in=2.0, z_lip=1.8, z_top=5.0, recess_in=3.6, z_recess=3.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 4.6, 4.6, z_base=2.2, z_girdle=4.6, z_apex=6.8)
    pips = union_all([
        make_domed_bead_mm(px, py, 1.5, 1.5, z_base=2.0, z_foot=4.4, z_peak=6.0, n_ang=16, n_rad=5)
        for px, py in ((0.0, 8.2), (0.0, -8.2), (-8.2, 0.0), (8.2, 0.0))
    ])
    return apply_standard_mount(clip_flat_back_mm(base + gem + pips), "stitch", 23.0, 23.0)


def c014_h04_curved_cuff_shield_plate() -> mf.Manifold:
    """Curved Chisa scalloped ribbon-bow & diamond-crest slender wrist cuff (tight deep-curved bow bangle)."""
    # Tight slender feminine wrist-bangle bow silhouette (~57mm chord x 26mm tall x 41mm deep C-wrap!)
    uL = np.array([[3.5, 3.2], [14.0, 7.6], [26.0, 8.8], [37.0, 6.0]])
    uR = np.array([[3.5, 7.2], [15.0, 12.2], [28.0, 13.0], [41.0, 9.2]])
    bL = np.array([[3.5, -7.2], [15.0, -12.2], [28.0, -13.0], [41.0, -9.2]])
    bR = np.array([[3.5, -3.2], [14.0, -7.6], [26.0, -8.8], [37.0, -6.0]])
    # Inner pleated satin bow fold ribbon sweeping horizontally through center of each bow eye
    mL = np.array([[4.5, -1.8], [16.5, -2.5], [29.0, -1.8], [37.5, -1.3]])
    mR = np.array([[4.5, 1.8], [16.5, 2.5], [29.0, 1.8], [37.5, 1.3]])
    # Scalloped swallowtail ribbon end-cap sealing outer bow loops
    cap_r = _ensure_ccw(np.array([[32.5, -11.2], [42.0, -9.0], [37.5, 0.0], [42.0, 9.0], [32.5, 11.2], [30.0, 0.0]], dtype=np.float64))
    bow_wings = mirror_x_union(
        build_sculpted_ribbon_mm(uL, uR, prof_concave_fluted_band(1.8, 5.6, 5.8, 4.0), n_s=52, n_u=20, z_base=-1.15)
        + build_sculpted_ribbon_mm(bL, bR, prof_concave_fluted_band(1.8, 5.6, 5.8, 4.0), n_s=52, n_u=20, z_base=-1.25)
        + build_sculpted_ribbon_mm(mL, mR, prof_baroque_keel(1.8, 5.4, sharpness=0.68), n_s=48, n_u=20, z_base=-1.35)
        + _beveled_polygon_prism(cap_r, z_thick=5.6, bevel=1.0, z_base=-1.40)
        + make_domed_bead_mm(35.5, 6.2, 1.9, 1.9, z_base=1.0, z_foot=4.4, z_peak=6.6, n_ang=18, n_rad=6)
        + make_domed_bead_mm(35.5, -6.2, 1.9, 1.9, z_base=1.0, z_foot=4.4, z_peak=6.6, n_ang=18, n_rad=6)
    )
    # Pinched center crimson diamond knot buckle + V-groove gem
    knot = _chamfered_box(13.0, 16.0, 7.0, bevel=1.3, cx=0.0, cy=0.0, z0=-1.45)
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.0, 10.6, 5.6, 7.6, 3.2, 4.4, z_base=-1.10, z_skirt=3.6, z_ridge=8.2, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.0, 4.2, z_base=3.0, z_girdle=6.8, z_apex=9.8)
    flat = clip_flat_back_mm(bow_wings + knot + bez + gem)
    bridges = [(-33.5, 0.0, 11.0, 2.8, 8.6, "x"), (33.5, 0.0, 11.0, 2.8, 8.6, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=24.5, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c014_p04_origami_lapel_badge() -> mf.Manifold:
    return make_chamfered_faction_badge(w_mm=42.0, h_mm=44.0, shape="hex", z_thick=6.2, recess_depth=1.8, emblem_style="chevron", mount="brooch_magnet")


def c014_p05_curved_boot_shield() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 22.0), (20.0, 18.0), (35.0, 6.0), (34.0, -14.0), (0.0, -20.0)])
    pl = _beveled_polygon_prism(outer, z_thick=6.0, bevel=1.5, z_base=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 9.4, z_base=2.5, z_girdle=6.2, z_apex=9.2)
    bolts = mirror_x_union(_hex_bolt_boss(24.0, 6.0, 2.0, 3.5, 6.8) + _hex_bolt_boss(24.0, -6.0, 2.0, 3.5, 6.8))
    return _curved_wrap_with_clean_bridges(pl + gem + bolts, r_horiz=46.0, r_vert=None, bridges=[(-24.0, 0.0, 14.0, 2.8, 9.0, "x"), (24.0, 0.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


# ===========================================================================
# C015 — YINLIN
# ===========================================================================
def c015_h01_puppet_string_collar_torque() -> mf.Manifold:
    """Curved Yinlin geometric puppet-string collar torque with double-arch collar frame & Zapstring diamond cross."""
    half_w = 56.0
    xs = np.linspace(-half_w, half_w, 15)
    y_u = 14.0 - 0.14 * np.abs(xs)
    y_l = -4.0 - 0.18 * np.abs(xs)
    ru = build_sculpted_ribbon_mm(np.column_stack([xs, y_u - 2.8]), np.column_stack([xs, y_u + 2.8]), prof_baroque_keel(1.8, 5.8, sharpness=0.68), n_s=72, n_u=22, z_base=-1.0)
    rl = build_sculpted_ribbon_mm(np.column_stack([xs, y_l - 2.6]), np.column_stack([xs, y_l + 2.6]), prof_baroque_keel(1.8, 5.4, sharpness=0.68), n_s=72, n_u=22, z_base=-1.0)
    # Puppet-string geometric V-rays connecting torque rails to suspended center control-cross
    rays_r = [
        _beveled_bar_2d((16.0, 12.0), (0.0, -16.0), width=3.4, z_thick=5.0, bevel=0.6),
        _beveled_bar_2d((36.0, 9.0), (20.0, -8.0), width=3.4, z_thick=5.0, bevel=0.6),
        _beveled_bar_2d((52.0, 6.0), (52.0, -13.0), width=4.4, z_thick=5.2, bevel=0.7),
        make_faceted_diamond_gem_mm(28.0, 2.0, 4.4, 6.2, z_base=0.0, z_girdle=4.6, z_apex=7.4),
    ]
    # Center puppet-master diamond cross pendant & crimson Zapstring gem
    cross = make_orthogonal_4pt_star_mm(0.0, -8.0, 18.0, 24.0, 22.0, 5.6, 5.6, z_base=-1.0, z_skirt=2.4, z_valley=5.6, z_apex=9.2)
    bez = make_beveled_diamond_bezel_mm(0.0, -6.0, 10.6, 14.0, 7.6, 10.2, 4.4, 6.0, z_base=-0.8, z_skirt=3.0, z_ridge=8.6, z_groove=5.0)
    gem = make_faceted_diamond_gem_mm(0.0, -6.0, 4.2, 5.8, z_base=3.0, z_girdle=6.6, z_apex=10.4)
    flat = clip_flat_back_mm(ru + rl + mirror_x_union(union_all(rays_r)) + cross + bez + gem)
    bridges = [(-42.0, -2.0, 14.0, 2.8, 9.2, "x"), (42.0, -2.0, 14.0, 2.8, 9.2, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=68.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c015_h02_faceted_diamond_cross_hairpin() -> mf.Manifold:
    """Yinlin bold flared 4-blade diamond-cross hair ornament with pierced X-frame, swept hairpin wings & red gem."""
    d_o = np.array([[0.0, 30.0], [-30.0, 0.0], [0.0, -30.0], [30.0, 0.0]], dtype=np.float64)
    frame = _open_beveled_frame_from_poly(d_o, frame_w=5.0, z_lip=2.2, z_ridge=7.2, name="yin_hp_fr")
    # 4 sharp flared blades along diagonal X + orthogonal cross needles
    blades = make_orthogonal_4pt_star_mm(0.0, 0.0, 38.0, 38.0, 38.0, 8.8, 8.8, z_base=-1.5, z_skirt=2.4, z_valley=5.6, z_apex=9.8, rot_deg=45.0)
    ortho = make_orthogonal_4pt_star_mm(0.0, 0.0, 34.0, 36.0, 36.0, 7.2, 7.2, z_base=-1.4, z_skirt=2.2, z_valley=5.0, z_apex=8.6)
    # Swept golden wing-barbs hugging horizontal axis
    wL = np.array([[18.0, 6.0], [32.0, 12.0], [42.0, 4.0], [34.0, -6.0]])
    wR = np.array([[18.0, 1.0], [30.0, 6.0], [37.0, 0.0], [30.0, -9.0]])
    wings = mirror_x_union(build_sculpted_ribbon_mm(wL, wR, prof_baroque_keel(1.8, 6.8, sharpness=0.64), n_s=44, n_u=20, z_base=-1.2))
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 12.8, 12.8, 9.2, 9.2, 5.4, 5.4, z_base=-1.2, z_skirt=3.2, z_ridge=9.8, z_groove=5.4)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.2, 5.2, z_base=3.4, z_girdle=7.4, z_apex=12.0)
    m = clip_flat_back_mm(frame + blades + ortho + wings + bez + gem)
    return add_flat_brooch_rig_mm(m, hair_clip_xy=(0.0, 0.0), magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(-18.0, 0.0), (18.0, 0.0)])


def c015_h03_curved_thigh_strap_buckle() -> mf.Manifold:
    """Thigh-contoured Yinlin garter/harness diamond buckle carapace with faceted Zapstring jewel & 22mm strap bridges."""
    hw, hh = 46.0, 28.0
    outer = _sym_poly_from_right([
        (0.0, hh + 4.0), (24.0, hh - 4.0), (hw, 14.0), (hw, -14.0), (24.0, -hh + 4.0), (0.0, -hh - 4.0),
    ])
    frame = _open_beveled_frame_from_poly(outer, frame_w=6.8, z_lip=2.2, z_ridge=7.0, name="yin_th_fr")
    bars = [
        _beveled_bar_2d((-42.0, 0.0), (42.0, 0.0), width=6.4, z_thick=6.2, bevel=1.0),
        _beveled_bar_2d((0.0, -28.0), (0.0, 28.0), width=6.4, z_thick=6.2, bevel=1.0),
    ]
    # Center faceted diamond bezel & jewel + corner puppet beads
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 14.0, 17.0, 10.2, 12.6, 6.0, 7.6, z_base=-1.0, z_skirt=2.8, z_ridge=8.6, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.8, 7.4, z_base=2.8, z_girdle=6.6, z_apex=10.4)
    beads = mirror_x_union(make_domed_bead_mm(38.0, 12.0, 2.8, 2.8, z_base=1.0, z_foot=5.4, z_peak=8.0, n_ang=20, n_rad=7) + make_domed_bead_mm(38.0, -12.0, 2.8, 2.8, z_base=1.0, z_foot=5.4, z_peak=8.0, n_ang=20, n_rad=7))
    flat = clip_flat_back_mm(union_all([frame, bez, gem, beads] + bars))
    bridges = [(-38.0, 0.0, 22.0, 3.4, 9.6, "x"), (38.0, 0.0, 22.0, 3.4, 9.6, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=78.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c015_p01_puppet_finger_ring() -> mf.Manifold:
    return motif_ring_or_bangle(inner_dia_mm=18.5, height_mm=11.0, wall_mm=2.4, open_gap_mm=3.5, claw_tip=True)


def c015_p02_waist_stud() -> mf.Manifold:
    m = motif_faceted_stud_or_button(dia_mm=24.0, shape="diamond", z_top=5.2, mount="stitch")
    bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 8.0, 10.2, 6.0, 7.8, 3.8, 5.2, z_base=2.0, z_skirt=4.4, z_ridge=6.6, z_groove=4.8)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 3.8, 5.2, z_base=2.4, z_girdle=5.2, z_apex=7.6)
    pips = mirror_x_union(make_domed_bead_mm(7.6, 0.0, 1.7, 1.7, z_base=2.0, z_foot=4.6, z_peak=6.2, n_ang=16, n_rad=5))
    return clip_flat_back(m + bez + gem + pips, z_min=0.0)


def c015_p03_ribbon_drop() -> mf.Manifold:
    d = motif_pendant_drop(w_mm=20.0, h_mm=44.0, style="spear", z_top=5.4)
    bar = _chamfered_box(18.0, 4.0, 5.8, bevel=0.7, cx=0.0, cy=10.0, z0=0.0)
    return clip_flat_back(d + bar, z_min=0.0)


def c015_h04_curved_zapstring_gauntlet_plate() -> mf.Manifold:
    """Curved Yinlin pierced gothic puppet-string lattice gauntlet cuff with twin wide diamond eyelets & sharp spiked knuckle lance."""
    # Wide-winged gothic dorsal-hand lancet cage (~122mm wide at eyelets x 126mm tall with sharp knuckle lance!)
    arch_outer = _sym_poly_from_right([
        (0.0, 58.0), (16.0, 34.0), (40.0, 6.0), (44.0, -30.0), (26.0, -48.0), (0.0, -40.0),
    ])
    cage = _open_beveled_frame_from_poly(arch_outer, frame_w=6.4, z_lip=2.2, z_ridge=7.4, name="yin_gnt_cage").translate([0.0, 0.0, -0.20])
    # Dramatic sharp spiked knuckle lance tip extending upward to y=+76mm + twin swept thorn wings!
    spike = make_orthogonal_4pt_star_mm(0.0, 54.0, 15.0, 24.0, 20.0, 4.4, 4.8, z_base=-1.15, z_skirt=2.4, z_valley=5.4, z_apex=9.4)
    bL = np.array([[13.0, 30.0], [32.0, 38.0], [49.0, 48.0]])
    bR = np.array([[16.0, 22.0], [34.0, 29.0], [45.0, 42.0]])
    barbs = mirror_x_union(build_sculpted_ribbon_mm(bL, bR, prof_baroque_keel(1.8, 7.0, sharpness=0.72), n_s=40, n_u=18, z_base=-1.10))
    # Pierced puppet-string X-lattice crossbars + horizontal wrist rail inside open gothic arch
    lattice = union_all([
        _beveled_bar_2d((-36.0, -32.0), (32.0, 22.0), width=4.0, z_thick=6.4, bevel=0.75, z_base=-1.05),
        _beveled_bar_2d((-32.0, 22.0), (36.0, -32.0), width=4.0, z_thick=6.4, bevel=0.75, z_base=-1.05),
        _beveled_bar_2d((0.0, -39.0), (0.0, 52.0), width=4.4, z_thick=6.6, bevel=0.80, z_base=-1.10),
        _beveled_bar_2d((-41.0, -12.0), (41.0, -12.0), width=4.4, z_thick=6.4, bevel=0.75, z_base=-1.05),
    ])
    # Twin bold flared diamond puppet-string eyelets projecting wide on L & R flanks (out to x = +-64mm!)
    ey_r = _ensure_ccw(np.array([[52.0, 5.0], [64.0, -12.0], [52.0, -29.0], [39.0, -12.0]], dtype=np.float64))
    eyelets = mirror_x_union(_open_beveled_frame_from_poly(ey_r, frame_w=4.0, z_lip=2.0, z_ridge=6.6).translate([0.0, 0.0, -0.15]))
    # Center Zapstring crimson diamond bezel & jewel + puppet-knot beads
    bez = make_beveled_diamond_bezel_mm(0.0, -6.0, 12.4, 16.4, 9.0, 12.0, 5.0, 7.0, z_base=-1.25, z_skirt=3.2, z_ridge=9.2, z_groove=5.2)
    gem = make_faceted_diamond_gem_mm(0.0, -6.0, 4.8, 6.8, z_base=3.0, z_girdle=7.0, z_apex=10.8)
    beads = mirror_x_union(make_domed_bead_mm(38.0, -28.0, 2.8, 2.8, z_base=0.5, z_foot=5.4, z_peak=8.2, n_ang=18, n_rad=6))
    flat = clip_flat_back_mm(union_all([cage, spike, barbs, lattice, eyelets, bez, gem, beads]))
    bridges = [(-37.0, -18.0, 16.0, 3.0, 9.2, "x"), (37.0, -18.0, 16.0, 3.0, 9.2, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=78.0, r_vert=145.0, bridges=bridges, max_edge_mm=2.0)


def c015_p04_puppeteer_waist_buckle() -> mf.Manifold:
    b = motif_belt_buckle_frame(w_mm=58.0, h_mm=42.0, style="diamond", z_top=6.2)
    bar = _beveled_bar_2d((0.0, -19.0), (0.0, 19.0), width=5.6, z_thick=5.8, bevel=0.8)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 26.5, 19.5, 19.5, 5.4, 5.4, z_base=0.0, z_skirt=2.4, z_valley=5.0, z_apex=8.2)
    return apply_standard_mount(clip_flat_back_mm(b + bar + cross), "magnet", 58.0, 42.0)


def c015_p05_curved_zapstring_boot_plate() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 24.0), (20.0, 18.0), (36.0, 6.0), (34.0, -16.0), (0.0, -22.0)])
    pl = _beveled_slab_from_poly(outer, bevel_in=3.4, z_lip=2.0, z_top=5.8, recess_in=6.4, z_recess=3.8)
    cross = make_orthogonal_4pt_star_mm(0.0, 0.0, 18.0, 16.0, 16.0, 5.0, 5.0, z_base=2.0, z_skirt=4.4, z_valley=6.4, z_apex=9.2)
    return _curved_wrap_with_clean_bridges(pl + cross, r_horiz=46.0, r_vert=None, bridges=[(-24.0, -2.0, 14.0, 2.8, 9.0, "x"), (24.0, -2.0, 14.0, 2.8, 9.0, "x")], max_edge_mm=2.0)


# ===========================================================================
# C016 — XIANGLI YAO
# ===========================================================================
def c016_h01_curved_prosthetic_forearm_cuff() -> mf.Manifold:
    """Signature Xiangli Yao curved mechanical prosthetic forearm armor plate with hex heatsink bay, tendon ribs & 3 strap bridges."""
    hw, hh = 62.0, 42.0
    outer = _sym_poly_from_right([
        (0.0, hh + 8.0), (26.0, hh + 2.0), (54.0, hh - 8.0), (hw, 20.0),
        (hw, -18.0), (52.0, -hh + 6.0), (24.0, -hh), (0.0, -hh - 6.0),
    ])
    shell = _beveled_polygon_prism(outer, z_thick=7.4, bevel=2.0, z_base=0.0, center_peak_add=0.6, name="xy_cuff_shell")
    # Recessed hexagonal bionic resonance-core vent bay in center
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
    hex_cut = _beveled_polygon_prism(np.column_stack([22.0 * np.cos(ang6), 22.0 * np.sin(ang6)]), z_thick=4.2, bevel=0.7, z_base=4.4)
    # 4 chamfered mechanical heatsink louver fins inside hex bay + central Electro prism node!
    fins = [_chamfered_box(30.0 - 0.35 * abs(fy), 2.4, 3.0, bevel=0.4, cx=0.0, cy=fy, z0=4.2) for fy in (-10.5, -3.5, 3.5, 10.5)]
    core_node = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.8, z_base=4.2, z_girdle=7.6, z_apex=10.4)
    # Swept bionic mechanical tendon armor ribs flanking hex bay on L & R
    tL = np.array([[24.0, -32.0], [34.0, -14.0], [36.0, 10.0], [26.0, 32.0]])
    tR = np.array([[31.0, -34.0], [42.0, -14.0], [44.0, 10.0], [34.0, 34.0]])
    tendons = mirror_x_union(build_sculpted_ribbon_mm(tL, tR, prof_concave_fluted_band(3.0, 8.8, 9.0, 6.6), n_s=56, n_u=22, z_base=1.0, name="xy_tendon"))
    # 6 precision socket-head hex armor fasteners around perimeter
    bolts = mirror_x_union(
        _hex_bolt_boss(48.0, 22.0, 2.5, 4.0, 8.4)
        + _hex_bolt_boss(52.0, 0.0, 2.5, 4.0, 8.4)
        + _hex_bolt_boss(48.0, -22.0, 2.5, 4.0, 8.4)
    )
    flat = clip_flat_back_mm((shell - hex_cut) + union_all(fins) + core_node + tendons + bolts)
    bridges = [(-46.0, 14.0, 20.0, 3.2, 9.6, "x"), (46.0, 14.0, 20.0, 3.2, 9.6, "x"), (0.0, -26.0, 20.0, 3.2, 9.6, "y")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=46.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c016_h02_huaxu_academy_hex_badge() -> mf.Manifold:
    """Precision Huaxu Academy Principal Investigator hexagonal chest badge with automata gear, orbital ring & constellation star."""
    badge = make_chamfered_faction_badge(w_mm=58.0, h_mm=64.0, shape="hex", z_thick=7.4, recess_depth=2.4, emblem_style="gear", mount="none")
    # Interlocking C^2 orbital science ring + 6 telemetry nodes + 4-point constellation star!
    p_in, p_out = _circle_ring_pts(15.5, 19.0, n=64)
    orb = build_closed_ring_ribbon_mm(p_in, p_out, prof_baroque_keel(4.2, 8.2, sharpness=0.62), n_u=22, z_base=2.5)
    nodes = union_all([
        make_domed_bead_mm(17.2 * math.cos(math.radians(k * 60.0 + 30.0)), 17.2 * math.sin(math.radians(k * 60.0 + 30.0)), 2.2, 2.2, z_base=4.0, z_foot=7.2, z_peak=9.4, n_ang=20, n_rad=7)
        for k in range(6)
    ])
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 16.5, 19.5, 19.5, 4.2, 4.2, z_base=4.0, z_skirt=6.8, z_valley=8.2, z_apex=11.0)
    lug_r = _chamfered_box(8.0, 18.0, 6.0, bevel=0.9, cx=28.5, cy=0.0, z0=0.0) + _hex_bolt_boss(29.0, 5.0, 1.8, 4.0, 6.8) + _hex_bolt_boss(29.0, -5.0, 1.8, 4.0, 6.8)
    m = clip_flat_back_mm(badge + orb + nodes + star + mirror_x_union(lug_r))
    return add_flat_brooch_rig_mm(m, brooch_xy=(0.0, 0.0), brooch_len=28.0, brooch_axis="x", magnets_xy=[(0.0, 0.0, 8.2)], stitches_xy=[(0.0, 18.0), (0.0, -18.0)])


def c016_h03_geometric_collar_torque_clasp() -> mf.Manifold:
    """Curved Xiangli Yao futuristic-academic geometric collar torque bridge clasp with Electro prism & hex bolts."""
    half_w = 52.0
    xs = np.linspace(-half_w, half_w, 15)
    y_u = 9.0 - 0.08 * np.abs(xs)
    y_l = -9.0 + 0.08 * np.abs(xs)
    ru = build_sculpted_ribbon_mm(np.column_stack([xs, y_u - 3.0]), np.column_stack([xs, y_u + 3.0]), prof_baroque_keel(2.0, 6.2, sharpness=0.72), n_s=64, n_u=20, z_base=-1.0)
    rl = build_sculpted_ribbon_mm(np.column_stack([xs, y_l - 3.0]), np.column_stack([xs, y_l + 3.0]), prof_baroque_keel(2.0, 6.2, sharpness=0.72), n_s=64, n_u=20, z_base=-1.0)
    end_r = _chamfered_box(16.0, 20.0, 6.6, bevel=1.2, cx=44.0, cy=0.0, z0=0.0)
    b_r = _hex_bolt_boss(44.0, 4.5, 2.0, 4.0, 7.6) + _hex_bolt_boss(44.0, -4.5, 2.0, 4.0, 7.6)
    # Central stepped hexagonal Electro resonance hub!
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    hex_h = _beveled_polygon_prism(np.column_stack([16.5 * np.cos(ang6), 16.5 * np.sin(ang6)]), z_thick=7.6, bevel=1.6, z_base=0.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 6.2, 8.4, z_base=3.0, z_girdle=7.6, z_apex=10.6)
    flat = clip_flat_back_mm(ru + rl + mirror_x_union(end_r + b_r) + hex_h + gem)
    bridges = [(-38.0, 0.0, 14.0, 2.8, 9.2, "x"), (38.0, 0.0, 14.0, 2.8, 9.2, "x")]
    return _curved_wrap_with_clean_bridges(flat, r_horiz=72.0, r_vert=None, bridges=bridges, max_edge_mm=2.0)


def c016_p01_coat_tactical_buckle() -> mf.Manifold:
    return make_tactical_qr_buckle(webbing_w_mm=22.0, style="hex_clasp", z_thick=7.8, part="frame_onepiece")


def c016_p02_cuff_button() -> mf.Manifold:
    ang6 = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    o = np.column_stack([12.0 * np.cos(ang6), 12.0 * np.sin(ang6)])
    base = _beveled_slab_from_poly(o, bevel_in=2.0, z_lip=1.8, z_top=5.2, recess_in=3.8, z_recess=3.6)
    gear = _beveled_polygon_prism(_gear_polygon(8, 3.6, 5.2), z_thick=2.0, bevel=0.3, z_base=3.6)
    return apply_standard_mount(clip_flat_back_mm(base + gear), "stitch", 24.0, 24.0)


def c016_p03_strap_clip() -> mf.Manifold:
    body = _chamfered_box(32.0, 18.0, 6.2, bevel=1.1, cx=0.0, cy=0.0, z0=0.0)
    slot = _beveled_slot_cutter(5.4, 12.0, 0.0, 6.2, flare=0.7, cx=-9.0, cy=0.0)
    bolts = _hex_bolt_boss(9.0, 4.4, 2.0, 3.5, 7.0) + _hex_bolt_boss(9.0, -4.4, 2.0, 3.5, 7.0)
    pin = make_domed_bead_mm(2.0, 0.0, 2.3, 2.3, z_base=2.5, z_foot=5.4, z_peak=7.4, n_ang=18, n_rad=6)
    return clip_flat_back((body - slot) + bolts + pin, z_min=0.0)


def c016_h04_curved_bionic_shoulder_pauldron() -> mf.Manifold:
    """Curved Xiangli Yao automata bionic shoulder pauldron transition plate with twin louver vents & 3 strap bridges."""
    hw, hh = 54.0, 36.0
    outer = _sym_poly_from_right([(0.0, hh + 8.0), (28.0, hh), (hw, 14.0), (hw - 4.0, -18.0), (26.0, -hh), (0.0, -hh - 6.0)])
    shell = _beveled_polygon_prism(outer, z_thick=7.4, bevel=2.0, z_base=0.0, center_peak_add=0.6)
    vent_r = _chamfered_box(16.0, 22.0, 3.4, bevel=0.5, cx=26.0, cy=0.0, z0=5.2)
    slats_r = union_all([_chamfered_box(13.0, 2.4, 2.6, bevel=0.35, cx=26.0, cy=fy, z0=4.8) for fy in (-7.0, 0.0, 7.0)])
    crest_L = np.array([[0.0, 34.0], [-8.0, 10.0], [-8.0, -14.0], [0.0, -32.0]])
    crest = build_sculpted_ribbon_mm(crest_L, mirror_x(crest_L), prof_concave_fluted_band(3.2, 9.2, 9.2, 6.8), n_s=48, n_u=20, z_base=1.0)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 5.4, 8.6, z_base=4.0, z_girdle=8.4, z_apex=11.4)
    bolts = mirror_x_union(_hex_bolt_boss(42.0, 14.0, 2.4, 4.0, 8.2) + _hex_bolt_boss(40.0, -14.0, 2.4, 4.0, 8.2))
    flat = clip_flat_back_mm((shell - mirror_x_union(vent_r)) + mirror_x_union(slats_r) + crest + gem + bolts)
    return _curved_wrap_with_clean_bridges(flat, r_horiz=74.0, r_vert=124.0, bridges=[(-38.0, 0.0, 20.0, 3.2, 9.6, "x"), (38.0, 0.0, 20.0, 3.2, 9.6, "x"), (0.0, -22.0, 16.0, 3.0, 9.2, "y")], max_edge_mm=2.0)


def c016_p04_huaxu_belt_buckle() -> mf.Manifold:
    return make_tactical_qr_buckle(webbing_w_mm=28.0, style="cobra", z_thick=8.0, part="frame_onepiece")


def c016_p05_curved_automata_shin_plate() -> mf.Manifold:
    outer = _sym_poly_from_right([(0.0, 26.0), (24.0, 20.0), (38.0, 10.0), (38.0, -12.0), (22.0, -22.0), (0.0, -26.0)])
    pl = _beveled_polygon_prism(outer, z_thick=6.6, bevel=1.6, z_base=0.0)
    bay = _chamfered_box(34.0, 22.0, 2.6, bevel=0.5, cx=0.0, cy=0.0, z0=4.8)
    fins = union_all([_chamfered_box(28.0, 2.4, 2.2, bevel=0.35, cx=0.0, cy=fy, z0=4.6) for fy in (-6.0, 0.0, 6.0)])
    bolts = mirror_x_union(_hex_bolt_boss(28.0, 10.0, 2.2, 3.5, 7.6) + _hex_bolt_boss(28.0, -10.0, 2.2, 3.5, 7.6))
    return _curved_wrap_with_clean_bridges((pl - bay) + fins + bolts, r_horiz=50.0, r_vert=None, bridges=[(-26.0, 0.0, 16.0, 3.0, 9.2, "x"), (26.0, 0.0, 16.0, 3.0, 9.2, "x")], max_edge_mm=2.0)


# ===========================================================================
# COMPLETE 16-CHARACTER SPECIFICATIONS REGISTRY (MW_102 C001 .. C016)
# ===========================================================================
CHARACTER_SPECS: list[dict] = [
    {
        "code": "C001",
        "slug": "Cartethyia_Fleurdelys",
        "name": "Cartethyia / Fleurdelys",
        "palette": ["#D8B458", "#2B4A82"],
        "notes": "Rinascita canonical default ensemble covering both Cartethyia & Fleurdelys signature gothic crown, gauntlet cuff armor, and baroque fleur-de-lis chest cross.",
        "parts": [
            {"id": "H01", "slug": "Curved_Thorn_Laurel_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Crown", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c001_h01_curved_thorn_laurel_crown},
            {"id": "H02", "slug": "Curved_Gothic_Gauntlet_Cuff_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm / Hand Armor (L/R)", "mount": "2x 16mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c001_h02_curved_gothic_gauntlet_cuff},
            {"id": "H03", "slug": "Pierced_Baroque_Chest_Fleur_Cross", "qty": 1, "hero": True, "curved": False, "symmetric": True, "needs_supports": False, "zone": "Center Chest", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c001_h03_pierced_baroque_fleur_cross},
            {"id": "H04", "slug": "Curved_Baroque_Shoulder_Trim_Arch", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder / Collarbone (L/R)", "mount": "2x 12mm Hidden Underside Cloak-Pin Bridges", "plate_group": "main", "builder": c001_h04_curved_baroque_shoulder_arch},
            {"id": "P01", "slug": "Waist_Filigree_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Waist Sash (L/R)", "mount": "Flush Ø6.2mm Magnet Pocket + Stitch Tunnel", "plate_group": "accent", "builder": c001_p01_waist_filigree_clasp},
            {"id": "P02", "slug": "Curved_Gothic_Boot_Spur", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "infill_override": "100%", "zone": "Boot Heel (L/R)", "mount": "2x Hidden Underside Heel-Strap Bridges", "plate_group": "accent", "builder": c001_p02_boot_spur},
            {"id": "P03", "slug": "Baroque_Corset_Eyelet", "qty": 8, "curved": False, "symmetric": True, "zone": "Bodice / Corset Lacing", "mount": "Open Lace Bore + Flat Z=0 Glue/Stitch Back (no rear mount)", "plate_group": "accent", "builder": c001_p03_corset_eyelet},
            {"id": "P04", "slug": "Gothic_Waist_Belt_Buckle", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Belt", "mount": "Open Belt-Bar Frame (no rear mount)", "plate_group": "accent", "builder": c001_p04_gothic_waist_buckle},
            {"id": "P05", "slug": "Curved_Gothic_Boot_Cuff_Trim", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Front Cuff (L/R)", "mount": "2x 14mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c001_p05_curved_boot_cuff_trim},
        ],
    },
    {
        "code": "C002",
        "slug": "The_Shorekeeper",
        "name": "The Shorekeeper",
        "palette": ["#D8DEE8", "#3B6FD8"],
        "notes": "Black Shores canonical default outfit with astral butterfly-crystal veil crown, geometric collar torque, and faceted 4-point star waist brooch.",
        "parts": [
            {"id": "H01", "slug": "Curved_Butterfly_Crystal_Veil_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Veil Crown", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c002_h01_curved_butterfly_veil_crown},
            {"id": "H02", "slug": "Curved_Diamond_Collar_Torque_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Neck / Collar", "mount": "2x 12mm Hidden Underside Ribbon Bridges", "plate_group": "main", "builder": c002_h02_geometric_diamond_collar_torque},
            {"id": "H03", "slug": "Faceted_4Pt_Star_Waist_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Waist", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + Stitch Tunnel", "plate_group": "main", "builder": c002_h03_faceted_star_waist_brooch},
            {"id": "H04", "slug": "Curved_Astral_Hair_Veil_Comb_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Back Hair / Veil Anchor", "mount": "2x Hidden MW_66 Hair-Clip Bridges + 4x Sew Eyelets", "plate_group": "main", "builder": c002_h04_curved_astral_veil_comb},
            {"id": "P01", "slug": "Astral_Star_Dress_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Gown & Sleeve Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c002_p01_star_stud},
            {"id": "P02", "slug": "Astral_Ankle_Ring_Cuff", "qty": 2, "curved": False, "symmetric": True, "infill_override": "100%", "zone": "Ankle (L/R)", "mount": "Open Slip-On Ring (no rear mount)", "plate_group": "accent", "builder": c002_p02_ankle_ring},
            {"id": "P03", "slug": "Crystal_Butterfly_Ribbon_Drop", "qty": 4, "curved": False, "symmetric": True, "zone": "Veil & Ribbon Ends", "mount": "Reinforced Top Jump-Ring Bail Only", "plate_group": "accent", "builder": c002_p03_ribbon_drop},
            {"id": "P04", "slug": "Black_Shores_Diamond_Mantle_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Shoulder Mantle (L/R)", "mount": "Flush Ø6.2mm Magnet Pocket + Stitch Tunnel", "plate_group": "accent", "builder": c002_p04_diamond_mantle_clasp},
            {"id": "P05", "slug": "Curved_Astral_Forearm_Ribbon_Cuff", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm / Wrist (L/R)", "mount": "2x 14mm Hidden Underside Elastic Bridges", "plate_group": "accent", "builder": c002_p05_curved_ribbon_cuff},
            {"id": "P06", "slug": "Curved_Back_Veil_Sash_Anchor_Plate", "qty": 1, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Lower Back Veil Sash", "mount": "2x 18mm Hidden Underside Sash Bridges", "plate_group": "accent", "builder": c002_p06_curved_back_sash_plate},
        ],
    },
    {
        "code": "C003",
        "slug": "Zani",
        "name": "Zani",
        "palette": ["#C8A048", "#23262E"],
        "notes": "Montelli Family canonical formal suit hardware: razor-sharp cravat spear, Montelli heraldic shield belt clasp, curved armored knuckle plates, and click-in collar tips.",
        "parts": [
            {"id": "H01", "slug": "Faceted_Montelli_Cravat_Tie_Spear", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Necktie / Cravat", "mount": "Flush 34mm Brooch Pin Bay + Ø8.2mm Magnet + Stitch Tunnel", "plate_group": "main", "builder": c003_h01_faceted_tie_spear},
            {"id": "H02", "slug": "Montelli_Shield_Crest_Belt_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Waist Belt", "mount": "Dual Beveled Belt Slots + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c003_h02_montelli_shield_belt_clasp},
            {"id": "H03", "slug": "Curved_Armored_Knuckle_Cuff_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Glove Knuckle / Cuff (L/R)", "mount": "2x 15mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c003_h03_curved_armored_knuckle_plate},
            {"id": "H04", "slug": "Curved_Forearm_Wrist_Guard_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm / Wrist Guard (L/R)", "mount": "2x 18mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c003_h04_curved_forearm_wrist_guard},
            {"id": "P01", "slug": "Tactical_Waistcoat_Buckle", "qty": 4, "curved": False, "symmetric": True, "zone": "Waistcoat Straps", "mount": "Dual Beveled Webbing Slots (no rear mount)", "plate_group": "accent", "builder": c003_p01_waistcoat_buckle},
            {"id": "P02", "slug": "Montelli_Shirt_Collar_Tip", "qty": 2, "curved": False, "symmetric": True, "zone": "Shirt Collar (L/R)", "mount": "Hidden Rear Click-In Collar Pinch-Clip Slot", "plate_group": "accent", "builder": c003_p02_collar_tip},
            {"id": "P03", "slug": "Click_In_Collar_Pinch_Clip", "qty": 2, "curved": False, "symmetric": False, "shared_utility": True, "infill_override": "100%", "zone": "Collar Tip Mounting Clip", "mount": "Click-In Spring Clip (100% infill)", "plate_group": "accent", "builder": c003_p03_collar_clip},
            {"id": "P04", "slug": "Tactical_Belt_Strap_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Belt & Harness Straps", "mount": "Through-Loop Strap Keeper (no rear mount)", "plate_group": "accent", "builder": c003_p04_strap_keeper},
            {"id": "P05", "slug": "Montelli_Coat_Epaulette_Shield", "qty": 2, "curved": False, "symmetric": True, "zone": "Coat Shoulders (L/R)", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet Pocket", "plate_group": "accent", "builder": c003_p05_coat_epaulette_shield},
        ],
        "flagged": [
            {
                "name": "Curved Demon Horns (L/R Pair)",
                "print_qty": 2,
                "reason": "Organic swept double-curved ridged demon horns require custom Blender/ZBrush organic sculpting (0 Tripo 3D policy).",
                "crop_frac": (0.46, 0.02, 0.96, 0.42),
            }
        ],
    },
    {
        "code": "C004",
        "slug": "Carlotta",
        "name": "Carlotta",
        "palette": ["#D6B462", "#A82848"],
        "notes": "Montelli heiress canonical Venetian-crystal ensemble: crystal-cut diamond chest brooch, curved Venetian filigree hair crest, baroque corset buckle, and holster clips.",
        "parts": [
            {"id": "H01", "slug": "Montelli_Crystal_Diamond_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Chest", "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c004_h01_montelli_crystal_chest_brooch},
            {"id": "H02", "slug": "Curved_Venetian_Filigree_Hairpin_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Hair / Side Crown", "mount": "2x Hidden MW_66 Hair-Clip Bridges + 4x Sew Eyelets", "plate_group": "main", "builder": c004_h02_venetian_filigree_hairpin_crest},
            {"id": "H03", "slug": "Baroque_Corset_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Corset", "mount": "Open Scrollwork Strap Loops + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c004_h03_baroque_corset_buckle},
            {"id": "H04", "slug": "Curved_Montelli_Shoulder_Capelet_Clasp", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder Capelet (L/R)", "mount": "2x Hidden MW_66 Cloak-Pin Bridges + 4x Sew Eyelets", "plate_group": "main", "builder": c004_h04_curved_shoulder_capelet_clasp},
            {"id": "P01", "slug": "Pistol_Holster_Strap_Clip", "qty": 2, "curved": False, "symmetric": True, "zone": "Thigh Pistol Holster", "mount": "Dual Beveled Webbing Slots (no rear mount)", "plate_group": "accent", "builder": c004_p01_pistol_holster_clip},
            {"id": "P02", "slug": "Venetian_Rosette_Cuff_Button", "qty": 6, "curved": False, "symmetric": True, "zone": "Jacket Cuffs & Bodice", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c004_p02_cuff_button},
            {"id": "P03", "slug": "Crystal_Ribbon_Finial_Drop", "qty": 4, "curved": False, "symmetric": True, "zone": "Bow & Cape Ribbon Ends", "mount": "Reinforced Top Jump-Ring Bail Only", "plate_group": "accent", "builder": c004_p03_ribbon_finial},
            {"id": "P04", "slug": "Baroque_Thigh_Garter_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Thigh Garter Strap", "mount": "Open Belt-Bar Frame (no rear mount)", "plate_group": "accent", "builder": c004_p04_thigh_garter_buckle},
            {"id": "P05", "slug": "Curved_Venetian_Boot_Cuff_Crest", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Front Cuff (L/R)", "mount": "2x 14mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c004_p05_curved_boot_cuff_crest},
        ],
    },
    {
        "code": "C005",
        "slug": "Phoebe",
        "name": "Phoebe",
        "palette": ["#E0BC54", "#2B5098"],
        "notes": "Order of the Deep acolyte canonical outfit: curved stained-glass rose-window hat crest, 8-ray golden sun-star chest brooch, and ornate cathedral-lantern waist medallion.",
        "parts": [
            {"id": "H01", "slug": "Curved_Stained_Glass_Hat_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Acolyte Wide-Brim Hat Front", "mount": "3x Hidden MW_66 Hat-Pin Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c005_h01_curved_stained_glass_hat_crest},
            {"id": "H02", "slug": "8Ray_Golden_Sun_Star_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Chest", "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c005_h02_sun_star_chest_brooch},
            {"id": "H03", "slug": "Ornate_Lantern_Waist_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Hip / Waist Pendant", "mount": "Top Jump Bail + Flush 24mm Brooch Pin Bay + Ø8.2mm Magnet", "plate_group": "main", "builder": c005_h03_lantern_waist_medallion},
            {"id": "H04", "slug": "Curved_Stained_Glass_Mantle_Clasp", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder Mantle (L/R)", "mount": "2x Hidden MW_66 Cloak-Pin Bridges + 4x Sew Eyelets", "plate_group": "main", "builder": c005_h04_curved_mantle_clasp},
            {"id": "P01", "slug": "Golden_Arch_Ribbon_Clip", "qty": 4, "curved": False, "symmetric": True, "zone": "Ribbon & Cape Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c005_p01_golden_ribbon_clip},
            {"id": "P02", "slug": "Acolyte_Collar_Cross_Stud", "qty": 4, "curved": False, "symmetric": True, "zone": "Collar & Mantle", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c005_p02_acolyte_collar_stud},
            {"id": "P03", "slug": "Order_Cloak_Dress_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Cape / Cloak Fastener", "mount": "Flush Ø6.2mm Magnet Pocket + Stitch Tunnel", "plate_group": "accent", "builder": c005_p03_dress_clasp},
            {"id": "P04", "slug": "Order_Gothic_Belt_Buckle", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Belt", "mount": "Open Belt-Bar Frame (no rear mount)", "plate_group": "accent", "builder": c005_p04_order_belt_buckle},
            {"id": "P05", "slug": "Curved_Acolyte_Sleeve_Sun_Plate", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Sleeve Cuffs (L/R)", "mount": "2x 14mm Hidden Underside Elastic Bridges", "plate_group": "accent", "builder": c005_p05_curved_sleeve_sun_plate},
            {"id": "P06", "slug": "Curved_Acolyte_Back_Sash_Shield", "qty": 1, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Lower Back Cape Sash", "mount": "2x 18mm Hidden Underside Sash Bridges", "plate_group": "accent", "builder": c005_p06_curved_acolyte_sash_shield},
        ],
    },
    {
        "code": "C006",
        "slug": "Brant",
        "name": "Brant",
        "palette": ["#D8A846", "#244872"],
        "notes": "Troupe of Fools captain canonical pirate ensemble: curved tricorne hat anchor-and-compass crest, ornate nautical helm belt buckle, and curved bandolier shoulder harness plate.",
        "parts": [
            {"id": "H01", "slug": "Curved_Pirate_Hat_Anchor_Compass_Crest", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Pirate Tricorne Hat", "mount": "3x Hidden MW_66 Hat-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c006_h01_curved_pirate_hat_anchor_crest},
            {"id": "H02", "slug": "Nautical_Compass_Helm_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Waist Belt", "mount": "Dual Belt Slots + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c006_h02_nautical_compass_belt_buckle},
            {"id": "H03", "slug": "Curved_Shoulder_Harness_Buckle_Plate", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder Bandolier", "mount": "2x 22mm Hidden Underside Harness Strap Bridges", "plate_group": "main", "builder": c006_h03_curved_shoulder_harness_plate},
            {"id": "H04", "slug": "Curved_Buccaneer_Forearm_Cuff_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm / Wrist Cuff (L/R)", "mount": "2x 18mm Hidden Underside Strap Bridges", "plate_group": "main", "builder": c006_h04_curved_buccaneer_cuff_plate},
            {"id": "P01", "slug": "Buccaneer_Compass_Coat_Button", "qty": 8, "curved": False, "symmetric": True, "zone": "Coat Front & Cuffs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c006_p01_coat_button},
            {"id": "P02", "slug": "Chest_Harness_D_Ring", "qty": 4, "curved": False, "symmetric": True, "zone": "Chest Leather Harness", "mount": "Open Harness Ring (no rear mount)", "plate_group": "accent", "builder": c006_p02_chest_harness_ring},
            {"id": "P03", "slug": "Pirate_Boot_Strap_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Boots (L/R)", "mount": "Open Belt-Bar Frame (no rear mount)", "plate_group": "accent", "builder": c006_p03_boot_buckle},
            {"id": "P04", "slug": "Troupe_Lapel_Anchor_Brooch", "qty": 2, "curved": False, "symmetric": True, "zone": "Coat Lapels (L/R)", "mount": "Flush Ø6.2mm Magnet Pocket + Stitch Tunnel", "plate_group": "accent", "builder": c006_p04_lapel_anchor_brooch},
            {"id": "P05", "slug": "Curved_Pirate_Boot_Anchor_Guard", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Front Guard (L/R)", "mount": "2x 16mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c006_p05_curved_boot_anchor_guard},
        ],
    },
    {
        "code": "C007",
        "slug": "Cantarella",
        "name": "Cantarella",
        "palette": ["#C8B8DC", "#4E2B7A"],
        "notes": "Fisalia head canonical jellyfish-Venetian ensemble: scalloped umbrella-medallion chest brooch, curved pearl-cage hairclips, and curved gothic lace choker centerpiece.",
        "parts": [
            {"id": "H01", "slug": "Scalloped_Venetian_Umbrella_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Chest", "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c007_h01_venetian_umbrella_chest_brooch},
            {"id": "H02", "slug": "Curved_Pearl_Cage_Filigree_Hairclip", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Hair Sides (L/R)", "mount": "2x Hidden MW_66 Hair-Clip Bridges + 4x Sew Eyelets", "plate_group": "main", "builder": c007_h02_pearl_cage_hairclip},
            {"id": "H03", "slug": "Curved_Gothic_Choker_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Neck Choker", "mount": "2x 14mm Hidden Underside Velvet-Ribbon Bridges", "plate_group": "main", "builder": c007_h03_curved_gothic_choker_clasp},
            {"id": "H04", "slug": "Curved_Fisalia_Wrist_Lace_Cuff", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrist / Glove Cuff (L/R)", "mount": "2x 14mm Hidden Underside Elastic Bridges", "plate_group": "main", "builder": c007_h04_curved_fisalia_wrist_cuff},
            {"id": "P01", "slug": "Corset_Filigree_Chain_Link", "qty": 6, "curved": False, "symmetric": True, "zone": "Waist & Hip Chain", "mount": "Interlocking Open Chain Link (no rear mount)", "plate_group": "accent", "builder": c007_p01_corset_chain_link},
            {"id": "P02", "slug": "Fisalia_Pearl_Cuff_Stud", "qty": 4, "curved": False, "symmetric": True, "zone": "Sleeve Cuffs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c007_p02_cuff_stud},
            {"id": "P03", "slug": "Jellyfish_Teardrop_Finial", "qty": 4, "curved": False, "symmetric": True, "zone": "Dress Hem & Sleeves", "mount": "Reinforced Top Jump-Ring Bail Only", "plate_group": "accent", "builder": c007_p03_drop_finial},
            {"id": "P04", "slug": "Venetian_Waist_Medallion_Clasp", "qty": 1, "curved": False, "symmetric": True, "zone": "Hip / Waist Drape", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet Pocket", "plate_group": "accent", "builder": c007_p04_venetian_waist_medallion},
            {"id": "P05", "slug": "Curved_Fisalia_Thigh_Lace_Arch", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Thigh Garter Lace (L/R)", "mount": "2x 16mm Hidden Underside Elastic Bridges", "plate_group": "accent", "builder": c007_p05_curved_thigh_lace_arch},
        ],
    },
    {
        "code": "C008",
        "slug": "Phrolova",
        "name": "Phrolova",
        "palette": ["#D8B058", "#8E1E2C"],
        "notes": "Fractsidus Overseer canonical crimson-gothic outfit: sculpted spider-lily hair brooch, mannequin-fitted curved rosette eye-patch, and conductor lyre-baton waist clasp.",
        "parts": [
            {"id": "H01", "slug": "Sculpted_Spider_Lily_Hair_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Side Hair Crest", "mount": "Flush MW_66 Hair-Clip Tunnel + Ø8.2mm Magnet + Stitch Tunnel", "plate_group": "main", "builder": c008_h01_spider_lily_hair_brooch},
            {"id": "H02", "slug": "Curved_Sculpted_Rosette_Eye_Patch", "qty": 1, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Right Eye (Mannequin-Fitted)", "mount": "2x 10.4mm Hidden Underside Elastic Temple Bridges", "plate_group": "main", "builder": c008_h02_curved_rosette_eyepatch},
            {"id": "H03", "slug": "Conductor_Baton_Lyre_Waist_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Waist", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c008_h03_conductor_baton_waist_clasp},
            {"id": "H04", "slug": "Curved_Gothic_Spider_Lily_Armband", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm / Sleeve Cuff (L/R)", "mount": "2x 15mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c008_h04_curved_gothic_armband},
            {"id": "P01", "slug": "Gothic_Lace_Ribbon_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Dress Ribbon Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c008_p01_lace_ribbon_clasp},
            {"id": "P02", "slug": "Crimson_Diamond_Coat_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Coat & Bodice", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c008_p02_diamond_coat_stud},
            {"id": "P03", "slug": "Gothic_Wing_Collar_Clip", "qty": 2, "curved": False, "symmetric": True, "zone": "Collar Tips (L/R)", "mount": "Hidden Rear Click-In Collar Pinch-Clip Slot", "plate_group": "accent", "builder": c008_p03_collar_clip},
            {"id": "P04", "slug": "Click_In_Collar_Pinch_Clip", "qty": 2, "curved": False, "symmetric": False, "shared_utility": True, "infill_override": "100%", "zone": "Collar Mounting Clip", "mount": "Click-In Spring Clip (100% infill)", "plate_group": "accent", "builder": c003_p03_collar_clip},
            {"id": "P05", "slug": "Curved_Gothic_Boot_Rosette_Plate", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Front Cuff (L/R)", "mount": "2x 14mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c008_p05_curved_boot_rosette_plate},
        ],
    },
    {
        "code": "C009",
        "slug": "Changli",
        "name": "Changli",
        "palette": ["#E0B44E", "#A82824"],
        "notes": "Jinzhou Magistrate Counselor canonical outfit: openwork phoenix-fan hairpin, curved Huanglong cloud-scroll collar clasp, and octagonal jade waist medallion.",
        "parts": [
            {"id": "H01", "slug": "Phoenix_Fan_Openwork_Hairpin", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Back/Side Hair Bun", "mount": "Flush MW_66 Hair-Clip Tunnel + Ø6.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c009_h01_phoenix_fan_hairpin},
            {"id": "H02", "slug": "Curved_Huanglong_Cloud_Collar_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Collar / Clavicle", "mount": "2x 12mm Hidden Underside Ribbon Bridges", "plate_group": "main", "builder": c009_h02_huanglong_cloud_collar_clasp},
            {"id": "H03", "slug": "Octagonal_Jade_Waist_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Pendant", "mount": "Top/Bottom Bails + 28mm Brooch Pin Bay + Ø8.2mm Magnet", "plate_group": "main", "builder": c009_h03_octagonal_jade_waist_medallion},
            {"id": "H04", "slug": "Curved_Vermilion_Shoulder_Cloud_Guard", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder Mantle (L/R)", "mount": "2x Hidden MW_66 Cloak-Pin Bridges + 4x Sew Eyelets", "plate_group": "main", "builder": c009_h04_curved_vermilion_shoulder_guard},
            {"id": "P01", "slug": "Huanglong_Cuff_Trim_Plaque", "qty": 4, "curved": False, "symmetric": True, "zone": "Sleeve Cuffs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c009_p01_cuff_trim_plaque},
            {"id": "P02", "slug": "Phoenix_Cord_Tassel_Drop", "qty": 4, "curved": False, "symmetric": True, "zone": "Waist & Sleeve Tassels", "mount": "Hollow Cord Aglet Chamber (no rear mount)", "plate_group": "accent", "builder": c009_p02_tassel_drop},
            {"id": "P03", "slug": "Plum_Blossom_Coat_Button", "qty": 6, "curved": False, "symmetric": True, "zone": "Coat Closure", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c009_p03_coat_button},
            {"id": "P04", "slug": "Huanglong_Jade_Sash_Buckle", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Sash Belt", "mount": "Open Belt-Bar Frame (no rear mount)", "plate_group": "accent", "builder": c009_p04_huanglong_sash_buckle},
            {"id": "P05", "slug": "Curved_Phoenix_Cloud_Belt_Plaque", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Waist Sash Sides (L/R)", "mount": "2x 16mm Hidden Underside Belt Bridges", "plate_group": "accent", "builder": c009_p05_curved_waist_side_plaque},
        ],
        "flagged": [
            {
                "name": "Sculpted Phoenix Feather Plumes (2x)",
                "print_qty": 2,
                "reason": "Organic multi-barb layered sweeping phoenix tail feathers require custom organic sculpting or real dyed cosplay feathers (0 Tripo 3D policy).",
                "ref_file": "06_changli_uwowo_official_feather_plumes.jpg",
                "crop_frac": (0.48, 0.00, 1.00, 0.72),
            }
        ],
    },
    {
        "code": "C010",
        "slug": "Camellya",
        "name": "Camellya",
        "palette": ["#D8D4DE", "#9E1F34"],
        "notes": "Black Shores Bloom Bearer canonical outfit: layered 6-petal camellia filigree chest brooch, curved thorny corset clasp, and curved camellia rosette hairpins.",
        "parts": [
            {"id": "H01", "slug": "Layered_6Petal_Camellia_Chest_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Chest", "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c010_h01_camellia_filigree_chest_brooch},
            {"id": "H02", "slug": "Curved_Thorny_Corset_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Waist Corset", "mount": "2x 14mm Hidden Underside Lacing/Strap Bridges", "plate_group": "main", "builder": c010_h02_curved_thorny_corset_clasp},
            {"id": "H03", "slug": "Curved_Camellia_Rosette_Hairpin", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Hair Sides (L/R)", "mount": "Hidden MW_66 Hair-Clip Bridge + 2x Sew Eyelets", "plate_group": "main", "builder": c010_h03_camellia_rosette_hairpin},
            {"id": "H04", "slug": "Curved_Thorny_Wrist_Vine_Cuff", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrist / Forearm (L/R)", "mount": "2x 14mm Hidden Underside Elastic Bridges", "plate_group": "main", "builder": c010_h04_curved_thorny_wrist_cuff},
            {"id": "P01", "slug": "Thorny_Chain_Link_Drop", "qty": 4, "curved": False, "symmetric": True, "zone": "Dress & Leg Straps", "mount": "Open Interlocking Chain Link (no rear mount)", "plate_group": "accent", "builder": c010_p01_chain_link_drop},
            {"id": "P02", "slug": "Camellia_Choker_Stud", "qty": 1, "curved": False, "symmetric": True, "zone": "Neck Choker", "mount": "Flush Ø6.2mm Magnet Pocket + Stitch Tunnel", "plate_group": "accent", "builder": c010_p02_choker_stud},
            {"id": "P03", "slug": "Corset_Diamond_Boot_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Boots (L/R)", "mount": "Open Strap Frame (no rear mount)", "plate_group": "accent", "builder": c010_p03_boot_clasp},
            {"id": "P04", "slug": "Camellia_Thigh_Garter_Medallion", "qty": 2, "curved": False, "symmetric": True, "zone": "Thigh Garter Strap", "mount": "Flush Ø6.2mm Magnet Pocket + Stitch Tunnel", "plate_group": "accent", "builder": c010_p04_thigh_garter_medallion},
            {"id": "P05", "slug": "Curved_Briar_Thorn_Boot_Arch", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Front Cuff (L/R)", "mount": "2x 14mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c010_p05_curved_briar_boot_arch},
        ],
        "flagged": [
            {
                "name": "Organic Blooming Vine Tendrils (2x)",
                "print_qty": 2,
                "reason": "Free-form twisting organic thorny blooming vines curling around limbs require flexible wire/foam craft or dedicated organic sculpt (0 Tripo 3D policy).",
                "crop_frac": (0.15, 0.25, 0.85, 0.85),
            }
        ],
    },
    {
        "code": "C011",
        "slug": "Jinhsi",
        "name": "Jinhsi",
        "palette": ["#E4C86E", "#5E9EA0"],
        "notes": "Jinzhou Magistrate canonical default outfit (NOT Peach Blossom alt): curved imperial guan hair-crown, curved Xiangyun cloud cloak clasps, faceted jade waist plaque, and hollow bells.",
        "parts": [
            {"id": "H01", "slug": "Curved_Jinzhou_Magistrate_Hair_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Imperial Guan Crown", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c011_h01_curved_magistrate_hair_crown},
            {"id": "H02", "slug": "Curved_Cloud_Scroll_Shoulder_Clasp", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder Cloak (L/R)", "mount": "2x Hidden MW_66 Cloak-Pin Bridges + Chain Bail", "plate_group": "main", "builder": c011_h02_cloud_scroll_shoulder_clasp},
            {"id": "H03", "slug": "Faceted_Celadon_Jade_Waist_Plaque", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist Pendant", "mount": "Top/Bottom Bails + 28mm Brooch Pin Bay + Ø8.2mm Magnet", "plate_group": "main", "builder": c011_h03_faceted_jade_waist_plaque},
            {"id": "H04", "slug": "Curved_Jinzhou_Sleeve_Cuff_Cloud_Arch", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Sleeve / Forearm Cuff (L/R)", "mount": "2x 16mm Hidden Underside Elastic Bridges", "plate_group": "main", "builder": c011_h04_curved_sleeve_cuff_cloud_arch},
            {"id": "P01", "slug": "Hollow_Imperial_Bell_Drop", "qty": 4, "curved": False, "symmetric": True, "zone": "Cloak & Waist Tassels", "mount": "Top Jump-Ring Bail Only (prints upright, 0 supports)", "plate_group": "accent", "builder": c011_p01_hollow_bell_drop},
            {"id": "P02", "slug": "Magistrate_Cloud_Collar_Frog", "qty": 2, "curved": False, "symmetric": True, "zone": "Mandarin Collar", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c011_p02_collar_frog},
            {"id": "P03", "slug": "Jinzhou_Clover_Sleeve_Pin", "qty": 4, "curved": False, "symmetric": True, "zone": "Wide Sleeves", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c011_p03_sleeve_pin},
            {"id": "P04", "slug": "Imperial_Jade_Sash_Buckle", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Sash Belt", "mount": "Open Belt-Bar Frame (no rear mount)", "plate_group": "accent", "builder": c011_p04_imperial_sash_buckle},
            {"id": "P05", "slug": "Curved_Jinzhou_Boot_Cloud_Guard", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Front Cuff (L/R)", "mount": "2x 14mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c011_p05_curved_boot_cloud_guard},
            {"id": "P06", "slug": "Curved_Jinzhou_Hip_Jade_Plaque", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Hip Sash Drape (L/R)", "mount": "2x 14mm Hidden Underside Strap Bridges + Tassel Bail", "plate_group": "accent", "builder": c011_p06_curved_hip_jade_plaque},
        ],
    },
    {
        "code": "C012",
        "slug": "Rover",
        "name": "Rover (Male & Female)",
        "palette": ["#D4B45A", "#232730"],
        "companion_prop": "MW_68_Wuthering_Waves_Pangu_Terminal",
        "notes": "Canonical Male & Female Rover default hardware kit: asymmetric Tacet-star chest clasp, curved shoulder harness plate, geometric belt buckle, boot chevrons & collar tips. Pairs seamlessly with `@CosplayDad3D` **`MW_68_Wuthering_Waves_Pangu_Terminal`**!",
        "parts": [
            {"id": "H01", "slug": "Asymmetric_Tacet_Star_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": False, "zone": "Chest / Harness", "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c012_h01_tacet_star_asymmetric_clasp},
            {"id": "H02", "slug": "Curved_Shoulder_Strap_Buckle_Plate", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder Harness", "mount": "2x 22mm Hidden Underside Harness Strap Bridges", "plate_group": "main", "builder": c012_h02_curved_shoulder_buckle_plate},
            {"id": "H03", "slug": "Geometric_Tacet_Waist_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Waist Belt", "mount": "Dual 30mm Beveled Belt Slots + Ø8.2mm Magnet Pocket", "plate_group": "main", "builder": c012_h03_geometric_waist_belt_buckle},
            {"id": "H04", "slug": "Curved_Tacet_Forearm_Bracer_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": False, "needs_supports": True, "zone": "Forearm Bracer (L/R)", "mount": "2x 18mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c012_h04_curved_tacet_forearm_bracer},
            {"id": "P01", "slug": "Curved_Boot_Chevron_Plate", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Vamp (L/R)", "mount": "Hidden Underside Boot-Strap Bridge", "plate_group": "accent", "builder": c012_p01_boot_chevron_plate},
            {"id": "P02", "slug": "Rover_Notched_Collar_Tip", "qty": 2, "curved": False, "symmetric": True, "zone": "Jacket Collar (L/R)", "mount": "Hidden Rear Click-In Collar Pinch-Clip Slot", "plate_group": "accent", "builder": c012_p02_collar_tip},
            {"id": "P03", "slug": "Click_In_Collar_Pinch_Clip", "qty": 2, "curved": False, "symmetric": False, "shared_utility": True, "infill_override": "100%", "zone": "Collar Mounting Clip", "mount": "Click-In Spring Clip (100% infill)", "plate_group": "accent", "builder": c012_p03_collar_clip},
            {"id": "P04", "slug": "Tactical_Belt_Strap_Keeper", "qty": 4, "curved": False, "symmetric": True, "zone": "Waist & Thigh Straps", "mount": "Through-Loop Strap Keeper (no rear mount)", "plate_group": "accent", "builder": c012_p04_strap_keeper},
            {"id": "P05", "slug": "Curved_Tacet_Thigh_Harness_Plate", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Thigh Harness (L/R)", "mount": "2x 18mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c012_p05_curved_thigh_harness_plate},
        ],
    },
    {
        "code": "C013",
        "slug": "Iuno",
        "name": "Iuno",
        "palette": ["#DFC26C", "#4A7CC8"],
        "notes": "Septimont Priestess canonical Greco-lunar ensemble: curved 3-tier crescent-moon tiara crown, circular lunar-scroll chest medallion, curved bracelet cuff, and hanging skirt medallions.",
        "parts": [
            {"id": "H01", "slug": "Curved_Crescent_Moon_Tiara_Crown", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Head / Lunar Tiara", "mount": "3x Hidden MW_66 Hair-Clip Bridges + 6x Sew Eyelets", "plate_group": "main", "builder": c013_h01_curved_crescent_moon_tiara},
            {"id": "H02", "slug": "Lunar_Scroll_Chest_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Center Chest", "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet + Stitch Tunnel", "plate_group": "main", "builder": c013_h02_lunar_scroll_chest_medallion},
            {"id": "H03", "slug": "Curved_Sculpted_Lunar_Bracelet_Cuff", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrist / Upper Arm (L/R)", "mount": "2x 16mm Hidden Underside Elastic Retention Bridges", "plate_group": "main", "builder": c013_h03_curved_sculpted_bracelet_cuff},
            {"id": "H04", "slug": "Curved_Greco_Lunar_Shoulder_Clasp", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shoulder Toga Clasp (L/R)", "mount": "2x Hidden MW_66 Cloak-Pin Bridges + 4x Sew Eyelets", "plate_group": "main", "builder": c013_h04_curved_lunar_shoulder_clasp},
            {"id": "P01", "slug": "Lunar_Skirt_Hem_Dress_Clasp", "qty": 4, "curved": False, "symmetric": True, "zone": "Pleated Skirt Hem", "mount": "Top Jump Bail + Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c013_p01_lunar_dress_clasp},
            {"id": "P02", "slug": "Crescent_Star_Hairpin", "qty": 2, "curved": False, "symmetric": True, "zone": "Twin Ponytail Hairpins", "mount": "Flush MW_66 Hair-Clip Tunnel", "plate_group": "accent", "builder": c013_p02_crescent_hairpin},
            {"id": "P03", "slug": "Celestial_6Pt_Star_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Bodice & Ribbon Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c013_p03_star_stud},
            {"id": "P04", "slug": "Septimont_Laurel_Belt_Buckle", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Belt", "mount": "Open Oval Belt-Bar Frame (no rear mount)", "plate_group": "accent", "builder": c013_p04_laurel_belt_buckle},
            {"id": "P05", "slug": "Curved_Greco_Lunar_Sandal_Crest", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Ankle Sandal Front (L/R)", "mount": "2x 12mm Hidden Underside Ribbon Bridges", "plate_group": "accent", "builder": c013_p05_curved_sandal_crest},
            {"id": "P06", "slug": "Curved_Septimont_Waist_Drape_Crest", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Waist Toga Drape (L/R)", "mount": "2x 14mm Hidden Underside Strap Bridges + Pendant Bail", "plate_group": "accent", "builder": c013_p06_curved_lunar_waist_drape_crest},
        ],
    },
    {
        "code": "C014",
        "slug": "Chisa",
        "name": "Chisa",
        "palette": ["#D64252", "#2A2E38"],
        "notes": "Canonical charcoal-and-crimson academy uniform hardware: origami geometric folded-ribbon collar crest, pierced faceted diamond bow brooch, curved hairband medallion, and coat buckles.",
        "parts": [
            {"id": "H01", "slug": "Geometric_Folded_Ribbon_Collar_Crest", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Sailor Collar Center", "mount": "Flush 30mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c014_h01_folded_ribbon_collar_crest},
            {"id": "H02", "slug": "Faceted_Diamond_Bow_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Ribbon Bow", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c014_h02_faceted_diamond_bow_brooch},
            {"id": "H03", "slug": "Curved_Geometric_Hairband_Medallion", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Headband / Crown", "mount": "2x Hidden MW_66 Hair-Clip Bridges + 4x Sew Eyelets", "plate_group": "main", "builder": c014_h03_curved_hairband_medallion},
            {"id": "H04", "slug": "Curved_Academy_Cuff_Shield_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Sleeve Cuff Armor (L/R)", "mount": "2x 16mm Hidden Underside Strap Bridges", "plate_group": "main", "builder": c014_h04_curved_cuff_shield_plate},
            {"id": "P01", "slug": "Academy_Coat_Belt_Clasp", "qty": 2, "curved": False, "symmetric": True, "zone": "Coat Waist & Cuffs", "mount": "Dual Beveled Webbing Slots (no rear mount)", "plate_group": "accent", "builder": c014_p01_belt_clasp},
            {"id": "P02", "slug": "Chevron_Bar_Hair_Clip", "qty": 4, "curved": False, "symmetric": False, "zone": "Side Hair Clips", "mount": "Flush MW_66 Hair-Clip Tunnel", "plate_group": "accent", "builder": c014_p02_geometric_hair_clip},
            {"id": "P03", "slug": "Octagonal_Uniform_Cuff_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Sleeve Cuffs & Skirt", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c014_p03_cuff_stud},
            {"id": "P04", "slug": "Origami_Hex_Lapel_Badge", "qty": 2, "curved": False, "symmetric": True, "zone": "Jacket Lapel / Pocket", "mount": "Flush 24mm Brooch Pin Bay + Ø8.2mm Magnet Pocket", "plate_group": "accent", "builder": c014_p04_origami_lapel_badge},
            {"id": "P05", "slug": "Curved_Academy_Boot_Shield_Plate", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Front Cuff (L/R)", "mount": "2x 14mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c014_p05_curved_boot_shield},
        ],
    },
    {
        "code": "C015",
        "slug": "Yinlin",
        "name": "Yinlin",
        "palette": ["#D8A842", "#9C222A"],
        "notes": "Zapstring puppeteer canonical dark-and-gold outfit: curved puppet-string collar torque, bold flared diamond-cross hairpin, curved thigh-strap harness buckle, and articulated gold finger rings.",
        "parts": [
            {"id": "H01", "slug": "Curved_Puppet_String_Collar_Torque", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "High Collar / Neck", "mount": "2x 14mm Hidden Underside Collar-Ribbon Bridges", "plate_group": "main", "builder": c015_h01_puppet_string_collar_torque},
            {"id": "H02", "slug": "Faceted_Diamond_Cross_Hairpin", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Back/Side Hair", "mount": "Flush MW_66 Hair-Clip Tunnel + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c015_h02_faceted_diamond_cross_hairpin},
            {"id": "H03", "slug": "Curved_Thigh_Strap_Harness_Buckle", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Thigh Garter Harness", "mount": "2x 22mm Hidden Underside Thigh-Strap Bridges", "plate_group": "main", "builder": c015_h03_curved_thigh_strap_buckle},
            {"id": "H04", "slug": "Curved_Zapstring_Forearm_Gauntlet_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearm / Wrist Cuff (L/R)", "mount": "2x 16mm Hidden Underside Elastic Bridges", "plate_group": "main", "builder": c015_h04_curved_zapstring_gauntlet_plate},
            {"id": "P01", "slug": "Gold_Puppet_Claw_Finger_Ring", "qty": 4, "curved": False, "symmetric": True, "infill_override": "100%", "zone": "Glove Fingers", "mount": "Open Slip-On Ring (no rear mount)", "plate_group": "accent", "builder": c015_p01_puppet_finger_ring},
            {"id": "P02", "slug": "Zapstring_Diamond_Waist_Stud", "qty": 6, "curved": False, "symmetric": True, "zone": "Waist & Dress Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c015_p02_waist_stud},
            {"id": "P03", "slug": "Puppet_Cord_Spear_Drop", "qty": 4, "curved": False, "symmetric": True, "zone": "Back Ribbon & Cord Drops", "mount": "Reinforced Top Jump-Ring Bail Only", "plate_group": "accent", "builder": c015_p03_ribbon_drop},
            {"id": "P04", "slug": "Puppeteer_Diamond_Waist_Buckle", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Belt", "mount": "Open Diamond Belt Frame + Ø8.2mm Magnet Pocket", "plate_group": "accent", "builder": c015_p04_puppeteer_waist_buckle},
            {"id": "P05", "slug": "Curved_Zapstring_Boot_Cuff_Plate", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Boot Front Cuff (L/R)", "mount": "2x 14mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c015_p05_curved_zapstring_boot_plate},
        ],
    },
    {
        "code": "C016",
        "slug": "Xiangli_Yao",
        "name": "Xiangli Yao",
        "palette": ["#C4CCD8", "#D4AF4E"],
        "notes": "Huaxu Academy Principal Investigator canonical bionic ensemble: curved mechanical prosthetic forearm cuff plate with heatsink bay, Huaxu Academy hex chest badge, and geometric collar torque clasp.",
        "parts": [
            {"id": "H01", "slug": "Curved_Prosthetic_Forearm_Cuff_Plate", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Right Prosthetic Forearm", "mount": "3x 20mm Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c016_h01_curved_prosthetic_forearm_cuff},
            {"id": "H02", "slug": "Huaxu_Academy_Hex_Chest_Badge", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Left Coat Lapel / Chest", "mount": "Flush 28mm Brooch Pin Bay + Ø8.2mm Magnet + 2x Stitch Tunnels", "plate_group": "main", "builder": c016_h02_huaxu_academy_hex_badge},
            {"id": "H03", "slug": "Curved_Geometric_Collar_Torque_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Coat High Collar", "mount": "2x 14mm Hidden Underside Collar-Strap Bridges", "plate_group": "main", "builder": c016_h03_geometric_collar_torque_clasp},
            {"id": "H04", "slug": "Curved_Bionic_Shoulder_Pauldron_Plate", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Right Prosthetic Shoulder", "mount": "3x Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c016_h04_curved_bionic_shoulder_pauldron},
            {"id": "P01", "slug": "Coat_Hex_Tactical_Buckle", "qty": 2, "curved": False, "symmetric": True, "zone": "Coat Waist & Sleeve Straps", "mount": "Dual Beveled Webbing Slots (no rear mount)", "plate_group": "accent", "builder": c016_p01_coat_tactical_buckle},
            {"id": "P02", "slug": "Huaxu_Gear_Cuff_Button", "qty": 6, "curved": False, "symmetric": True, "zone": "Coat Front & Cuffs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c016_p02_cuff_button},
            {"id": "P03", "slug": "Automata_Webbing_Strap_Clip", "qty": 4, "curved": False, "symmetric": False, "zone": "Harness & Apron Straps", "mount": "Beveled Webbing Slot (no rear mount)", "plate_group": "accent", "builder": c016_p03_strap_clip},
            {"id": "P04", "slug": "Huaxu_Academy_Cobra_Belt_Buckle", "qty": 1, "curved": False, "symmetric": True, "zone": "Waist Tactical Belt", "mount": "Dual 28mm Beveled Webbing Slots (no rear mount)", "plate_group": "accent", "builder": c016_p04_huaxu_belt_buckle},
            {"id": "P05", "slug": "Curved_Automata_Shin_Boot_Plate", "qty": 2, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Shin / Boot Guard (L/R)", "mount": "2x 16mm Hidden Underside Strap Bridges", "plate_group": "accent", "builder": c016_p05_curved_automata_shin_plate},
        ],
    },
]


def _run_dry_geometry_test(specs: list[dict]) -> None:
    """Fast local geometry + watertight manifold + tri-count + island sanity test."""
    print(f"Running fast dry geometry audit for {len(specs)} characters...", flush=True)
    failures = []
    for sp in specs:
        for p in sp["parts"]:
            uid = p["id"]
            is_hero = bool(p.get("hero", False)) or uid.startswith("H")
            try:
                s = p["builder"]()
                if not isinstance(s, mf.Manifold):
                    s = build123d_to_manifold(s, name=f"{sp['code']}_{uid}")
                st = s.status()
                decs = s.decompose()
                # Match export_verified_stl dust pruning tolerance
                if len(decs) > 1:
                    decs_s = sorted(decs, key=lambda x: x.volume(), reverse=True)
                    if all(d.volume() / max(decs_s[0].volume(), 1e-6) < 0.005 for d in decs_s[1:]):
                        s = decs_s[0]
                        decs = [s]
                bb = s.bounding_box()
                dx, dy, dz = bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]
                nt = s.num_tri()
                min_t = 2000 if is_hero else 250
                ok = (st == mf.Error.NoError) and (len(decs) == 1) and (nt >= min_t) and (max(dx, dy) <= 230.0) and (dz >= 2.2)
                tag = "OK  " if ok else "FAIL"
                print(f"  [{tag}] {sp['code']}-{uid:3s} {p['slug']:42s} | {dx:5.1f}x{dy:5.1f}x{dz:4.1f}mm | {nt:6,d} tris | isl={len(decs)}", flush=True)
                if not ok:
                    failures.append((sp["code"], uid, p["slug"], st, len(decs), nt, dx, dy, dz))
            except Exception as exc:
                print(f"  [ERR ] {sp['code']}-{uid:3s} {p['slug']}: {exc}", flush=True)
                failures.append((sp["code"], uid, p["slug"], str(exc)))
    if failures:
        print(f"\nDRY AUDIT FAILED ({len(failures)} issues):")
        for f in failures:
            print(" ", f)
        sys.exit(1)
    print(f"\nDRY AUDIT 100% PASS across all {len(specs)} characters!")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build MW_102 Wuthering Waves Cosplay Accessories (C001-C016)")
    parser.add_argument("--only", nargs="*", help="Subset of character codes to build, e.g. C001 C002")
    parser.add_argument("--pull-refs", action="store_true", help="Pull canonical references first")
    parser.add_argument("--no-blender", action="store_true", help="Skip Blender renders")
    parser.add_argument("--dry-geometry", action="store_true", help="Fast geometry-only test (no Drive writes)")
    parser.add_argument("--skip-index", action="store_true", help="Skip rebuilding series MODEL_LISTING.md")
    args = parser.parse_args()

    t_start = time.time()
    wanted = {c.strip().upper() for c in args.only} if args.only else None
    specs = [sp for sp in CHARACTER_SPECS if wanted is None or sp["code"] in wanted]

    if args.pull_refs:
        qs = [q for q in get_mw102_reference_queries() if wanted is None or q.code in wanted]
        proof = Path(tempfile.gettempdir()) / "mw102_wuwa_refs_proof.png"
        pull_series_references(SERIES_CODE, qs, proof_out=proof, max_imgs_per_char=6)

    if args.dry_geometry:
        _run_dry_geometry_test(specs)
        return

    manifests = []
    qa_failures = []
    for sp in specs:
        try:
            man = run_series_character_build(
                SERIES_CODE,
                sp,
                render_blender=not args.no_blender,
                write_listing=True,
                strict_qa=True,
                rebuild_series_index_after=False,
            )
            manifests.append(man)
        except Exception as exc:
            print(f"[QA FAIL RECORDED] {SERIES_CODE}-{sp['code']} {sp['name']}: {exc}", flush=True)
            qa_failures.append((sp["code"], sp["name"], str(exc)))

    if not args.skip_index:
        idx_path = rebuild_series_index(SERIES_CODE)
        print(f"\n[INDEX OK] Rebuilt {idx_path}", flush=True)

    # Cross-character hero distinctness audit across entire MW_102 series!
    sroot = get_series_root(SERIES_CODE)
    dist = audit_series_distinctness(sroot)
    print(
        f"[DISTINCTNESS] Scanned {dist['characters_scanned']} chars, {dist['heroes_scanned']} heroes | "
        f"duplicates={len(dist['duplicates'])} | PASSED={dist['passed']}",
        flush=True,
    )
    if qa_failures:
        print(f"\nSUMMARY OF QA FAILURES ({len(qa_failures)}):")
        for code, nm, err in qa_failures:
            print(f"  - {code} ({nm}): {err}")
        sys.exit(1)
    if not dist["passed"]:
        raise RuntimeError(f"Duplicate hero fingerprints found: {dist['duplicates']}")

    print(f"\nALL {len(manifests)} MW_102 CHARACTERS COMPLETED IN {time.time() - t_start:.1f}s!", flush=True)


if __name__ == "__main__":
    main()
