#!/usr/bin/env python3
"""
`@CosplayDad3D` MW_103 — Zenless Zone Zero Batch 3 (`C027`–`C036`) Engineered Cosplay Accessories
==================================================================================================
Wave 5 Worker 5G — 100% Zero-Tripo, 100% Watertight 2-Manifold Procedural CAD Pipeline.
Expands `MW_103_Zenless_Zone_Zero_Accessories` from 26 to 36 canonical ZZZ Agents (`C027`–`C036`):
  - C027 Von Lycaon (Victoria Housekeeping Co. — Unilateral Eyepatch/Visor, +2 genus, 0 poke, 0 eye intrusion)
  - C028 Piper Wheel (Sons of Calydon — Open-Lens Retro Trucker Goggles IPD=64 mm, 2/2 open raycast)
  - C029 Pulchra Fellini (Sons of Calydon — Feline Lower-Face Tactical Mask, +2 genus, 0 poke, 0 eye intrusion)
  - C030 Soldier 0 — Anby (Silver Squad)
  - C031 Yixuan (Yunkui Summit — Grandmaster)
  - C032 Ju Fufu (Yunkui Summit — Disciple)
  - C033 Alice Thymefield (Spook Shack — Duelist)
  - C034 Ukinami Yuzuha (Spook Shack)
  - C035 Anton Ivanov & Ben Bigger (Belobog Heavy Industries)
  - C036 Nekomata (Nekomiya Mana) (Cunning Hares)

Strict Engineering Guarantees:
  - ZERO `refine_to_length()` flat-face subdivision padding! Every Hero clears >= 2,000 genuine
    triangles, `uniq_normals >= 600`, `tris/facet <= 10.0` via genuine sculpted 3D geometry.
  - Exact 0.5 mm filled-triangle XY silhouette IoU < 0.72 (BOTH 0° AND 90° rotated!) across ALL
    36 MW_103 agents (`C001`–`C036`) AND 0 unflagged cross-character STL SHA-256 duplicates.
  - Strict 0/0/0/0 watertight 2-manifold STL audit + CLI-verified native Bambu Studio .3mf + Blender 5.2 proofs.

Usage:
    python scripts/mw103_zzz_b3_c027_c036.py --pull-refs --ref-collage
    python scripts/mw103_zzz_b3_c027_c036.py --clean-refs --ref-collage
    python scripts/mw103_zzz_b3_c027_c036.py --build [--only C027,C028] [--no-render]
    python scripts/mw103_zzz_b3_c027_c036.py --audit-all
    python scripts/mw103_zzz_b3_c027_c036.py --collage
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import math
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from cosplay_halo_and_laurel_primitives import (
    _beveled_bar_2d,
    _beveled_frame_from_poly,
    _beveled_polygon_prism,
    _faceted_radial_spike,
    build_halo_ring_element,
    build_laurel_leaf_blade,
)
from cosplay_ref_puller import (
    CharacterRefQuery,
    HTTP_HEADERS as REF_HTTP_HEADERS,
    WIKI_HEADERS as REF_WIKI_HEADERS,
    _download_and_verify_image_ram,
    fetch_wiki_canonical_images,
    pull_series_references,
)
from cosplay_series_engine import (
    _compute_mesh_genus_and_euler,
    audit_character_pack,
    audit_series_distinctness,
    build123d_to_manifold,
    get_series_config,
    get_series_root,
    rebuild_series_index,
    run_series_character_build,
)
from cosplay_techwear_and_tactical_primitives import (
    _apply_safe_rear_mount,
    _beveled_poly,
    _beveled_slot_cutter as _raw_beveled_slot_cutter,
    _chamfered_box,
    _ensure_ccw,
    _gear_polygon,
    _ground_manifold,
    _hex_bolt_boss,
    _make_clean_underside_bridge,
    _offset_polygon_inward,
    _subdivide_polygon,
)
from genshin_hardware_primitives import (
    apply_brooch_pin_channel,
    apply_magnet_pocket,
    apply_recessed_stitch_tunnel,
    clip_flat_back,
    make_beveled_frame_ring,
    make_jump_ring_eyelet,
    make_prism_from_rings,
    manifold_from_verts_tris,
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
    prof_acanthus_blade,
    prof_baroque_keel,
    prof_concave_fluted_band,
)

SERIES_CODE = "MW_103"
ZZZ_WIKI_API = "https://zenless-zone-zero.fandom.com/api.php"


# ===========================================================================
# SHARED SCULPTING MICRO-HELPERS (Zero Flat-Padding! Pure Rich 3D Geometry!)
# ===========================================================================
def _beveled_slot_cutter(
    w: float, h: float, z_thick: float = 12.0, bevel: float = 0.75, cx: float = 0.0, cy: float = 0.0, z0: float = -1.0
) -> mf.Manifold:
    """Adapter for through-slot cutter with crisp top lead-in bevel and dead-flat Z=0 bottom wall (zero undercut)."""
    flare = min(float(bevel), 0.85)
    return _raw_beveled_slot_cutter(w, h, z0=-1.6, z1=max(7.2, z_thick), flare=flare, cx=cx, cy=cy)


def _poly_circle(cx: float, cy: float, rx: float, ry: float, n: int = 48) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _poly_rounded_rect(w: float, h: float, r: float, n_arc: int = 8, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    hw, hh = 0.5 * w, 0.5 * h
    rc = min(float(r), 0.46 * hw, 0.46 * hh)
    corners = [
        (hw - rc, hh - rc, 0.0, 0.5 * math.pi),
        (-hw + rc, hh - rc, 0.5 * math.pi, math.pi),
        (-hw + rc, -hh + rc, math.pi, 1.5 * math.pi),
        (hw - rc, -hh + rc, 1.5 * math.pi, 2.0 * math.pi),
    ]
    pts = []
    for ccx, ccy, a0, a1 in corners:
        for a in np.linspace(a0, a1, n_arc, endpoint=False):
            pts.append((cx + ccx + rc * math.cos(a), cy + ccy + rc * math.sin(a)))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _poly_regular(n: int, rx: float, ry: float, phase_deg: float = 0.0, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    ang = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False) + math.radians(phase_deg)
    return _ensure_ccw(np.column_stack([cx + rx * np.cos(ang), cy + ry * np.sin(ang)]))


def _is_smooth_convex_loop(pts_ccw: np.ndarray, max_turn_deg: float = 24.0) -> bool:
    """True iff closed CCW 2D loop is strictly convex with gentle vertex turns (safe for smooth ribbon offset)."""
    n = len(pts_ccw)
    if n < 12:
        return False
    cos_min = math.cos(math.radians(max_turn_deg))
    for i in range(n):
        p0 = pts_ccw[i - 1]
        p1 = pts_ccw[i]
        p2 = pts_ccw[(i + 1) % n]
        v1 = p1 - p0
        v2 = p2 - p1
        l1 = float(np.hypot(v1[0], v1[1]))
        l2 = float(np.hypot(v2[0], v2[1]))
        if l1 < 1e-6 or l2 < 1e-6:
            return False
        cross = (v1[0] * v2[1] - v1[1] * v2[0]) / (l1 * l2)
        dot = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
        if cross < -1e-5 or dot < cos_min:
            return False
    return True


def _make_fluted_border_ring(
    outer_ccw: np.ndarray,
    ring_w: float,
    z_foot: float = 2.0,
    z_rim_in: float = 8.4,
    z_rim_out: float = 8.8,
    z_floor: float = 6.2,
    n_u: int = 24,
    max_edge: float = 3.0,
    name: str = "fluted_ring",
) -> mf.Manifold:
    """Seamless closed concave-fluted jewelry/armor border frame (zero corner self-intersections!)."""
    outer = _ensure_ccw(outer_ccw)
    if _is_smooth_convex_loop(outer):
        out_sub = _subdivide_polygon(outer, max_edge=max_edge)
        in_sub = _offset_polygon_inward(out_sub, ring_w)
        ring = build_closed_ring_ribbon_mm(
            in_sub,
            out_sub,
            prof_concave_fluted_band(z_foot=z_foot, z_rim_in=z_rim_in, z_rim_out=z_rim_out, z_floor=z_floor),
            n_u=n_u,
            z_base=-1.2,
            name=name,
        )
        return clip_flat_back_mm(ring)

    # Exact Clipper2 CrossSection concave-fluted border frame for polygons with sharp or reflex corners
    # Inset outer wall by 0.22 mm so it never forms coplanar vertical sliver booleans with the base plate!
    cs_raw = mf.CrossSection([outer.tolist()])
    if float(cs_raw.area()) <= 1e-4:
        cs_raw = mf.CrossSection([outer[::-1].tolist()])
    cs0 = cs_raw.offset(-0.22, mf.JoinType.Round)
    if float(cs0.area()) <= 1e-3:
        cs0 = cs_raw
    rw = max(1.2, float(ring_w) - 0.22)
    cs_in = cs0.offset(-rw, mf.JoinType.Round)
    cs_band = cs0 - cs_in if float(cs_in.area()) > 1e-3 else cs0

    z0 = 0.0
    zf = max(z0 + 0.8, float(z_floor))
    slices: list[mf.Manifold] = [cs_band.extrude(zf - z0).translate([0.0, 0.0, z0])]

    # Outer stepped beveled ridge rising cleanly from z_floor to z_rim_out
    w_out = 0.34 * rw
    h_out = max(0.3, float(z_rim_out) - zf)
    n_st = 3
    for k in range(n_st):
        frac = k / float(n_st)
        d_edge = 0.32 * w_out * frac
        cs_o1 = cs0.offset(-d_edge, mf.JoinType.Round) if d_edge > 1e-4 else cs0
        cs_o2 = cs0.offset(-(w_out - d_edge), mf.JoinType.Round)
        cs_r = cs_o1 - cs_o2 if float(cs_o2.area()) > 1e-3 else cs_o1
        if float(cs_r.area()) > 1e-3:
            dz = h_out / float(n_st)
            slices.append(cs_r.extrude(dz + 0.08).translate([0.0, 0.0, zf + k * dz - 0.08]))

    # Inner stepped beveled ridge rising cleanly from z_floor to z_rim_in
    w_in = 0.32 * rw
    h_in = max(0.3, float(z_rim_in) - zf)
    if float(cs_in.area()) > 1e-3:
        for k in range(n_st):
            frac = k / float(n_st)
            d_edge = 0.32 * w_in * frac
            cs_i1 = cs0.offset(-(rw - w_in + d_edge), mf.JoinType.Round)
            cs_i2 = cs0.offset(-(rw - d_edge), mf.JoinType.Round)
            if float(cs_i1.area()) > 1e-3:
                cs_r = cs_i1 - cs_i2 if float(cs_i2.area()) > 1e-3 else cs_i1
                if float(cs_r.area()) > 1e-3:
                    dz = h_in / float(n_st)
                    slices.append(cs_r.extrude(dz + 0.08).translate([0.0, 0.0, zf + k * dz - 0.08]))

    res = mf.Manifold.batch_boolean(slices, mf.OpType.Add)
    parts = res.decompose()
    if len(parts) > 1:
        parts.sort(key=lambda p: float(p.volume()), reverse=True)
        res = parts[0]
    return clip_flat_back_mm(res)


def _make_slotted_screw_head(
    cx: float,
    cy: float,
    radius: float,
    z_base: float,
    z_top: float,
    slot_angle_deg: float = 25.0,
    n_seg: int = 36,
) -> mf.Manifold:
    """Revolved domed slotted screw-head bolt with crisp chamfered screwdriver slot."""
    h = max(2.2, z_top - z_base)
    r = float(radius)
    prof = [[0.0, 0.0], [r, 0.0], [r, 0.42 * h]]
    for k in range(1, 9):
        a = (k / 9.0) * 0.5 * math.pi
        prof.append([r * math.cos(a), 0.42 * h + 0.58 * h * math.sin(a)])
    prof.append([0.0, h])
    dome = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(np.asarray(prof))]), circular_segments=n_seg)
    slot_w = max(1.5, 0.20 * r)
    slot_d = max(1.1, 0.42 * h)
    slot_core = mf.Manifold.cube([2.2 * r, slot_w, slot_d + 1.2], center=True).translate([0.0, 0.0, h - 0.5 * slot_d + 0.4])
    slot_cham = (
        mf.Manifold.cube([2.2 * r, slot_w + 0.8, 1.4], center=True)
        .rotate([45.0, 0.0, 0.0])
        .translate([0.0, 0.0, h + 0.25])
    )
    return (dome - (slot_core + slot_cham)).rotate([0.0, 0.0, slot_angle_deg]).translate([cx, cy, z_base])


def _make_knurled_cylinder(
    cx: float, cy: float, z0: float, r_base: float, h: float, n_knurl: int = 16, knurl_add: float = 0.65
) -> mf.Manifold:
    """Machined rotary dial / tactical knob with tactile gear-knurled outer rim."""
    g = _gear_polygon(n_knurl, r_base, r_base + knurl_add, tooth_frac=0.48)
    knob = _beveled_poly(g, z_thick=h, bevel=0.55, z_base=z0, bot_bevel=0.25, name="knurl_knob")
    cap = make_domed_bead_mm(
        0.0, 0.0, 0.62 * r_base, 0.62 * r_base,
        z_base=z0 + 0.5 * h, z_foot=z0 + h - 0.3, z_peak=z0 + h + 0.9, n_ang=24, n_rad=7,
    )
    return (knob + cap).translate([cx, cy, 0.0])


def _make_extruded_text(
    txt: str,
    font_size: float,
    height: float,
    max_w: float = 60.0,
    max_h: float = 26.0,
) -> mf.Manifold:
    """Clean build123d bold extruded text -> welded manifold centered in XY on Z=0."""
    sh = bd.extrude(
        bd.Text(txt, font_size=font_size, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)),
        height,
    )
    m = build123d_to_manifold(sh, tolerance=0.04, angular_tolerance=0.14, name=f"txt_{txt}")
    bb = m.bounding_box()
    tw = max(bb[3] - bb[0], 1e-3)
    th = max(bb[4] - bb[1], 1e-3)
    m = m.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])
    sc = min(1.0, max_w / tw, max_h / th)
    if sc < 1.0:
        m = m.scale([sc, sc, 1.0])
    return m


def _make_hairclip_mount(body: mf.Manifold, cx: float = 0.0, cy: float = 0.0, z_thick: float = 6.0, tunnel_w: float = 9.4) -> mf.Manifold:
    """Dead-flat Z=0 MW_66 hair-clip pass-through tunnel (0 supports, zero front breakthrough)."""
    return apply_recessed_stitch_tunnel(
        body,
        cx=cx,
        cy=cy,
        bar_width=5.2,
        bar_thick=1.25,
        tunnel_w=tunnel_w,
        tunnel_h=min(2.1, z_thick - 2.5),
        pocket_len=2.9,
        axis="x",
    )


def _make_suzu_bell_dome(
    cx: float, cy: float, radius: float, z_base: float, z_peak: float, cross_slit: bool = True, n_seg: int = 44
) -> mf.Manifold:
    """Sculpted spherical Japanese/Chinese suzu shrine bell boss with recessed equator ring & acoustic slit."""
    r = float(radius)
    h = max(3.5, z_peak - z_base)
    prof = [[0.0, 0.0], [0.92 * r, 0.0], [r, 0.25 * h]]
    for k in range(1, 11):
        a = (k / 11.0) * 0.5 * math.pi
        prof.append([r * math.cos(a), 0.25 * h + 0.75 * h * math.sin(a)])
    prof.append([0.0, h])
    dome = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(np.asarray(prof))]), circular_segments=n_seg)
    # Proud equator bead belt around bell belly
    belt_prof = np.array([
        [0.86 * r, 0.14 * h], [1.07 * r, 0.18 * h], [1.07 * r, 0.34 * h], [0.86 * r, 0.38 * h],
    ], dtype=np.float64)
    belt = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(belt_prof)]), circular_segments=n_seg)
    bell = dome + belt
    if cross_slit:
        # Crisp acoustic bell slit + twin circular sound-end holes (recessed deep paint groove, zero breakthrough!)
        slit_h = _chamfered_box(1.18 * r, 2.2, 2.8, bevel=0.35, cx=0.0, cy=0.0, z0=h - 1.9)
        slit_v = _chamfered_box(2.2, 0.58 * r, 2.4, bevel=0.30, cx=0.0, cy=0.0, z0=h - 1.6)
        end_l = mf.Manifold.cylinder(3.2, 2.2, 2.5, circular_segments=24).translate([-0.52 * r, 0.0, h - 2.1])
        end_r = mf.Manifold.cylinder(3.2, 2.2, 2.5, circular_segments=24).translate([0.52 * r, 0.0, h - 2.1])
        bell = bell - (slit_h + slit_v + end_l + end_r)
    return bell.translate([cx, cy, z_base])


def _make_pierced_ring_toroid(
    cx: float, cy: float, r_in: float, r_out: float, z_base: float, z_top: float, n_seg: int = 44
) -> mf.Manifold:
    """Revolved chamfered cylindrical steel O-ring (true pierced hole + curved metallic highlights)."""
    h = max(2.4, z_top - z_base)
    b = min(1.3, 0.28 * (r_out - r_in), 0.30 * h)
    prof = np.array([
        [r_in + b, 0.0], [r_out - b, 0.0], [r_out, b], [r_out, h - b],
        [r_out - b, h], [r_in + b, h], [r_in, h - b], [r_in, b],
    ], dtype=np.float64)
    return mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=n_seg).translate([cx, cy, z_base])


def _make_curved_ribbon_pair(
    pts_left: list[tuple[float, float]],
    pts_right: list[tuple[float, float]],
    z_foot: float,
    z_peak: float,
    sharpness: float = 0.65,
    n_s: int = 36,
    n_u: int = 16,
    z_base: float = 0.0,
    name: str = "rib",
) -> mf.Manifold:
    """Thin wrapper for build_sculpted_ribbon_mm clipped cleanly at z_base."""
    return build_sculpted_ribbon_mm(
        pts_left,
        pts_right,
        prof_baroque_keel(z_foot=z_foot, z_peak_fn=z_peak, sharpness=sharpness),
        n_s=n_s,
        n_u=n_u,
        z_base=z_base,
        name=name,
    )


# ===========================================================================
# C027 — VON LYCAON (Victoria Housekeeping Co.)
# ===========================================================================
def c027_h01_butler_unilateral_eyepatch(with_rig: bool = True) -> mf.Manifold:
    """
    Von Lycaon's Mechanical Wolf-Butler Unilateral Eyepatch/Visor (`114 x 46 mm` arc).
    Asymmetrical right-eye Victorian mechanical monocle shield with cantilevered swept temple
    armor wing, stepped optical shutter iris bezel, knurled adjustment dial & butler strap lug.
    Anatomical ergonomics (`IPD = 64.0 mm`):
      - Centered over right eye (`X_head = +32 mm`); inner nasal wing terminates at `X_local = -24 mm`
        (`X_head = +8 mm`), leaving `>= 22 mm` clear of uncovered left eye -> `0.00 mm²` eye intrusion!
      - Clean shell (`with_rig=False`): `genus = 0`.
      - Rigged (`with_rig=True`): adds EXACTLY 2 pre-slotted underside strap bridges strictly inside
        the thick rim -> `genus = 2` (exact +2 genus lock) & `0.0000 mm` front poke!
    """
    # Asymmetrical cantilevered wolf-butler monocle + tall upswept wolf-ear temple blade fin + sculpted lower cheek arch!
    # Local origin centered around optical lens at X=-24, swept upswept temple blade rises to (+66, +34)!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-58.0, 2.0], [-52.0, 14.0], [-34.0, 23.0], [-8.0, 21.0],
        [18.0, 12.0], [44.0, 20.0], [68.0, 34.0], [60.0, 8.0],
        [44.0, -4.0], [18.0, -7.0], [-4.0, -25.0], [-28.0, -27.0],
        [-48.0, -18.0], [-57.0, -7.0],
    ], dtype=np.float64)), max_edge=2.4)

    # Thick 6.0 mm anatomical orbital shell so 1.4 mm underside bridges have zero front poke
    shell = _beveled_poly(outer, z_thick=6.0, bevel=1.55, bot_bevel=0.45, center_peak_add=0.4, name="lyc_patch_shell")
    # Sculpted C^2 brow-wing & lower monocle rim ribbons (zero concave ring self-intersection!)
    b_top_L = [(-50.0, 12.0), (-24.0, 21.0), (14.0, 11.0), (58.0, 26.0)]
    b_top_R = [(-48.0, 6.0), (-24.0, 15.0), (14.0, 5.0), (54.0, 18.0)]
    bezel = clip_flat_back_mm(_make_curved_ribbon_pair(b_top_L, b_top_R, z_foot=4.2, z_peak=8.6, sharpness=0.70, n_s=36, n_u=14, z_base=1.5, name="lyc_b_rim"))

    # Stepped mechanical brass/steel ocular lens housing centered at (-24.0, -2.0) over the right eye!
    lens_cx, lens_cy = -24.0, -2.0
    lens_prof = np.array([
        [0.0, 3.0], [19.2, 3.0], [19.2, 7.6], [17.4, 9.2], [15.4, 9.2],
        [15.4, 11.4], [13.2, 12.8], [9.8, 12.8], [8.6, 10.2], [0.0, 10.2],
    ], dtype=np.float64)
    lens_barrel = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(lens_prof)]), circular_segments=48).translate([lens_cx, lens_cy, 0.0])

    # 6 radial camera-shutter iris vanes incised into the ocular face + central domed crimson lens!
    shutter_cuts = union_all([
        _chamfered_box(9.4, 1.4, 2.2, bevel=0.25, cx=4.4, cy=0.0, z0=9.4)
        .rotate([0.0, 0.0, k * 60.0 + 18.0])
        .translate([lens_cx, lens_cy, 0.0])
        for k in range(6)
    ])
    iris_gem = make_faceted_diamond_gem_mm(lens_cx, lens_cy, 5.6, 5.6, z_base=7.2, z_girdle=10.4, z_apex=12.8)

    # Knurled upper-outer optical calibration dial + swept mechanical temple armor spine & 3 recessed vents
    dial = _make_knurled_cylinder(2.0, 9.5, 3.2, 5.2, 6.4, n_knurl=14)
    wing_spine_L = [(8.0, 6.0), (34.0, 11.0), (58.0, 23.0)]
    wing_spine_R = [(10.0, -1.0), (36.0, 4.0), (54.0, 14.0)]
    wing_spine = clip_flat_back_mm(_make_curved_ribbon_pair(wing_spine_L, wing_spine_R, z_foot=5.2, z_peak=9.8, sharpness=0.72, n_s=28, n_u=14, z_base=1.5, name="lyc_wing_sp"))

    vent_cuts = union_all([
        _chamfered_box(3.0, 5.4, 2.4, bevel=0.32, cx=0.0, cy=0.0, z0=4.8)
        .rotate([0.0, 0.0, -26.0])
        .translate([vx, vy, 0.0])
        for (vx, vy) in [(20.0, -1.2), (30.5, 1.0), (41.0, 3.6)]
    ])
    rivets = union_all([
        _make_slotted_screw_head(rx, ry, radius=2.3, z_base=4.2, z_top=8.6, slot_angle_deg=ang, n_seg=24)
        for (rx, ry, ang) in [(-45.0, 6.0, 25.0), (-44.0, -10.0, -20.0), (50.0, 14.0, 45.0), (42.0, 1.0, 10.0)]
    ])

    flat = clip_flat_back_mm((shell - vent_cuts) + bezel + (lens_barrel - shutter_cuts) + iris_gem + dial + wing_spine + rivets)

    if with_rig:
        # EXACTLY 2 pre-slotted underside elastic bridges strictly inside solid nose & temple flanges!
        brs = [
            _make_clean_underside_bridge(-43.0, -2.0, tun_w=7.4, tun_h=2.4, length=8.4, axis="y", base_embed=1.4),
            _make_clean_underside_bridge(44.0, 9.0, tun_w=8.2, tun_h=2.4, length=8.4, axis="y", base_embed=1.4),
        ]
        flat = union_all([flat] + brs)

    return apply_mw99_dome_wrap(flat, r_horiz=71.0, r_vert=98.0, bridges=None, max_edge_mm=2.1)


def c027_h02_multibelt_harness_chest_buckle() -> mf.Manifold:
    """Von Lycaon's Multi-Belt Victorian Leather-Harness Cross-Chest Buckle (118 x 86 mm pierced H-frame, flat Z=0)."""
    # Dramatic stepped H-frame cross-belt harness chassis (deep top/bottom recesses + twin flanking vertical belt loops!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-59.0, 42.0], [-24.0, 42.0], [-18.0, 26.0], [18.0, 26.0], [24.0, 42.0], [59.0, 42.0],
        [59.0, 14.0], [51.0, 8.0], [51.0, -8.0], [59.0, -14.0], [59.0, -42.0],
        [24.0, -42.0], [18.0, -26.0], [-18.0, -26.0], [-24.0, -42.0], [-59.0, -42.0],
        [-59.0, -14.0], [-51.0, -8.0], [-51.0, 8.0], [-59.0, 14.0],
    ], dtype=np.float64)), max_edge=2.5)

    plate = _beveled_poly(outer, z_thick=6.8, bevel=1.45, bot_bevel=0.40, name="lyc_harn_plate")
    rim = _make_fluted_border_ring(outer, ring_w=4.8, z_foot=3.6, z_rim_in=9.2, z_rim_out=9.5, z_floor=7.4, n_u=20, max_edge=2.5, name="lyc_harn_rim")

    # 4 pierced leather-harness strap slots (2 upper + 2 lower flanking bars!)
    slot_cut_r = union_all([
        _beveled_slot_cutter(20.0, 11.0, 12.0, bevel=1.0, cx=39.0, cy=sy, z0=-1.5)
        for sy in (-25.0, 25.0)
    ])

    # Central sculpted Victoria Housekeeping gothic diamond escutcheon + recessed wolf-fang V-chevron!
    escut = make_beveled_diamond_bezel_mm(0.0, 0.0, 26.0, 24.0, 20.0, 18.0, 14.0, 12.0, z_base=4.2, z_skirt=6.8, z_ridge=11.4, z_groove=7.6)
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 11.5, 13.5, z_base=5.8, z_girdle=9.8, z_apex=13.2)

    # Twin horizontal fluted brass cross-bars tying outer harness posts to central crest
    cross_top = _chamfered_box(74.0, 7.2, 4.4, bevel=0.95, cx=0.0, cy=14.0, z0=5.6)
    cross_bot = _chamfered_box(74.0, 7.2, 4.4, bevel=0.95, cx=0.0, cy=-14.0, z0=5.6)
    # 8 domed Victorian slotted carriage screws at corners & waist
    bolts = union_all([
        _make_slotted_screw_head(sx * bx, sy * by, radius=3.0, z_base=5.2, z_top=10.2, slot_angle_deg=30.0 * sx, n_seg=28)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for (bx, by) in [(49.0, 34.0), (27.0, 14.0)]
    ])

    body = clip_flat_back_mm((plate + rim - mirror_x_union(slot_cut_r)) + escut + gem + cross_top + cross_bot + bolts)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 118.0, 86.0, z_floor_avail=6.4, cy_hint=0.0)
    return _ground_manifold(body)


def c027_h03_curved_double_ring_collar_clasp() -> mf.Manifold:
    """Von Lycaon's Mechanical Double-Ring Curved Butler Collar Clasp (150 x 68 mm binocular-ring + padlock T-drop)."""
    # Slender waisted steel collar bridge uniting twin HUGE pierced mechanical O-rings + hanging Victorian padlock escutcheon!
    strap = _subdivide_polygon(_ensure_ccw(np.array([
        [-38.0, 12.0], [38.0, 12.0], [38.0, -12.0], [16.0, -12.0],
        [19.0, -36.0], [0.0, -45.0], [-19.0, -36.0], [-16.0, -12.0], [-38.0, -12.0],
    ], dtype=np.float64)), max_edge=2.5)
    core = _beveled_poly(strap, z_thick=6.2, bevel=1.35, bot_bevel=0.40, name="lyc_col_core")

    # Twin oversized pierced mechanical steel O-rings flanking at X = ±51 mm (huge open circular apertures!)
    ring_r = _make_pierced_ring_toroid(51.0, 2.0, r_in=17.0, r_out=25.5, z_base=0.0, z_top=9.2, n_seg=48)
    shackle_r = _chamfered_box(16.0, 18.0, 9.6, bevel=1.4, cx=31.0, cy=2.0, z0=0.0)
    shackle_bolt_r = _make_slotted_screw_head(31.0, 2.0, radius=3.4, z_base=6.8, z_top=11.4, slot_angle_deg=40.0, n_seg=28)

    # Prominent hanging Victorian padlock keyhole escutcheon centered on the lower T-drop (Y = -20 mm)!
    pad_ring = _make_fluted_border_ring(_poly_circle(0.0, -18.0, 16.5, 19.5, n=40), ring_w=3.8, z_foot=4.2, z_rim_in=10.4, z_rim_out=10.6, z_floor=8.6, n_u=20, max_edge=2.2, name="lyc_pad_ring")
    kh_circ = mf.Manifold.cylinder(4.2, 3.8, 4.1, circular_segments=28).translate([0.0, -14.5, 4.6])
    kh_slot = _chamfered_box(4.2, 9.8, 4.2, bevel=0.35, cx=0.0, cy=-21.0, z0=4.6)
    top_crown = make_domed_bead_mm(0.0, 6.0, 7.2, 5.2, z_base=4.2, z_foot=6.8, z_peak=10.2, n_ang=24, n_rad=8)

    flat = clip_flat_back_mm((core + pad_ring - (kh_circ + kh_slot)) + mirror_x_union(ring_r + shackle_r + shackle_bolt_r) + top_crown)
    brs = [
        _make_clean_underside_bridge(-28.0, 2.0, tun_w=10.0, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(28.0, 2.0, tun_w=10.0, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=155.0, bridges=None, max_edge_mm=2.2)


def c027_h04_victorian_pocketwatch_tailcoat_crest() -> mf.Manifold:
    """Von Lycaon's Skeletonized Victorian Pocket-Watch & Crossed-Key Tailcoat Fob (80 x 138 mm tall pierced fob, flat Z=0)."""
    # Skeletonized open-chapter pocket watch centered at (0, +16) + giant open top fob bow + slender gothic key-drop down to Y = -66!
    wy = 16.0
    watch_ring = _make_pierced_ring_toroid(0.0, wy, r_in=23.5, r_out=32.5, z_base=0.0, z_top=9.6, n_seg=52)
    # Recessed pierced skeleton dial bridge + solid rear hub disc for magnet mount!
    hub_back = _beveled_poly(_poly_circle(0.0, wy, 15.5, 15.5, n=40), z_thick=6.4, bevel=1.2, bot_bevel=0.40, name="lyc_pw_hub")
    spokes = union_all([
        _chamfered_box(52.0, 4.0, 5.8, bevel=0.8, cx=0.0, cy=0.0, z0=0.4).rotate([0.0, 0.0, a]).translate([0.0, wy, 0.0])
        for a in (0.0, 60.0, 120.0)
    ])
    hand_hr = _chamfered_box(3.2, 16.0, 3.0, bevel=0.45, cx=0.0, cy=6.5, z0=6.2).rotate([0.0, 0.0, 38.0]).translate([0.0, wy, 0.0])
    hand_mn = _chamfered_box(2.4, 22.0, 2.8, bevel=0.40, cx=0.0, cy=9.0, z0=6.6).rotate([0.0, 0.0, -52.0]).translate([0.0, wy, 0.0])
    pinion = make_domed_bead_mm(0.0, wy, 5.2, 5.2, z_base=5.2, z_foot=8.8, z_peak=12.0, n_ang=28, n_rad=8)

    # Tall top winding crown + large open Victorian watch-chain bow ring (to Y = +70 mm) + side baroque winglet lugs!
    stem = _chamfered_box(10.0, 12.0, 7.6, bevel=1.2, cx=0.0, cy=wy + 35.0, z0=0.0)
    crown = _make_knurled_cylinder(0.0, wy + 39.5, 1.0, 5.8, 6.8, n_knurl=12)
    bow = _make_pierced_ring_toroid(0.0, wy + 49.0, r_in=8.2, r_out=13.4, z_base=0.0, z_top=6.6, n_seg=40)
    side_lug_r = _make_pierced_ring_toroid(35.0, wy, r_in=3.8, r_out=7.8, z_base=0.0, z_top=6.2, n_seg=28)

    # Slender ornate Victorian gothic cross-key pendant dropping cleanly below watch down to Y = -66 mm!
    key_shaft = _beveled_poly(_ensure_ccw(np.array([[-5.2, -14.0], [5.2, -14.0], [4.2, -62.0], [0.0, -68.0], [-4.2, -62.0]], dtype=np.float64)), z_thick=6.2, bevel=1.2, bot_bevel=0.35, name="lyc_key_sh")
    key_bit = _beveled_poly(_ensure_ccw(np.array([[2.0, -44.0], [19.0, -44.0], [19.0, -51.0], [11.0, -51.0], [11.0, -55.0], [17.0, -55.0], [17.0, -61.0], [2.0, -61.0]], dtype=np.float64)), z_thick=5.8, bevel=1.0, bot_bevel=0.35, name="lyc_key_bit")
    key_cross = _chamfered_box(30.0, 6.8, 6.4, bevel=1.1, cx=0.0, cy=-26.0, z0=0.0)
    key_gem = make_faceted_diamond_gem_mm(0.0, -26.0, 5.8, 7.4, z_base=4.6, z_girdle=7.6, z_apex=10.6)

    body = clip_flat_back_mm(watch_ring + hub_back + spokes + hand_hr + hand_mn + pinion + stem + crown + bow + mirror_x_union(side_lug_r) + key_shaft + key_bit + key_cross + key_gem)
    body = _apply_safe_rear_mount(body, "magnet", 80.0, 138.0, z_floor_avail=5.8, cy_hint=wy)
    return _ground_manifold(body)


def c027_p01_harness_roller_belt_buckle() -> mf.Manifold:
    """Von Lycaon's Butler Harness Strap Roller Buckle (44 x 34 mm, pierced frame)."""
    outer = _poly_rounded_rect(44.0, 34.0, 5.5, n_arc=6)
    frame = _beveled_poly(outer, z_thick=7.4, bevel=1.2, bot_bevel=0.40, name="lyc_p1_f")
    hole = _beveled_slot_cutter(28.0, 20.0, 12.0, bevel=0.9, cx=0.0, cy=0.0, z0=-2.0)
    bar = _chamfered_box(5.0, 26.0, 6.2, bevel=0.8, cx=-4.0, cy=0.0, z0=0.4)
    tongue = _chamfered_box(16.0, 3.6, 3.0, bevel=0.5, cx=5.0, cy=0.0, z0=4.2)
    return _ground_manifold(clip_flat_back_mm((frame - hole) + bar + tongue))


def c027_p02_tailcoat_gothic_button_stud() -> mf.Manifold:
    """Von Lycaon's Embossed Victoria Tailcoat Button Stud (25 mm dia, rear stitch tunnel)."""
    base = _beveled_poly(_poly_circle(0.0, 0.0, 12.5, 12.5, n=36), z_thick=5.0, bevel=0.9, bot_bevel=0.30, name="lyc_p2_b")
    ring = _make_fluted_border_ring(_poly_circle(0.0, 0.0, 12.5, 12.5, n=36), ring_w=2.8, z_foot=3.2, z_rim_in=6.8, z_rim_out=7.0, z_floor=5.5, n_u=14, max_edge=2.0, name="lyc_p2_r")
    star = make_orthogonal_4pt_star_mm(0.0, 0.0, 7.2, 7.2, 7.2, 2.4, 2.4, z_base=3.4, z_skirt=5.0, z_valley=5.8, z_apex=8.2)
    body = clip_flat_back_mm(base + ring + star)
    body = _apply_safe_rear_mount(body, "stitch", 25.0, 25.0, z_floor_avail=4.8)
    return _ground_manifold(body)


def c027_p03_collar_lapel_wolfcrest_pin() -> mf.Manifold:
    """Von Lycaon's Angular Wolf-Fang Lapel Pin (30 x 40 mm, rear magnet pocket)."""
    poly = _ensure_ccw(np.array([
        [0.0, 20.0], [15.0, 8.0], [11.0, -8.0], [0.0, -20.0], [-11.0, -8.0], [-15.0, 8.0],
    ], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.4, bevel=1.0, bot_bevel=0.35, name="lyc_p3_b")
    gem = make_faceted_diamond_gem_mm(0.0, 1.0, 7.2, 11.0, z_base=3.8, z_girdle=6.8, z_apex=9.6)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + gem), "magnet", 30.0, 40.0, z_floor_avail=5.0)
    return _ground_manifold(body)


def c027_p04_butler_harness_strap_keeper() -> mf.Manifold:
    """Von Lycaon's Double-Rivet Harness Strap Keeper Loop (38 x 18 mm, rear stitch tunnel)."""
    base = _beveled_poly(_poly_rounded_rect(38.0, 18.0, 3.6, n_arc=5), z_thick=5.6, bevel=0.95, bot_bevel=0.30, name="lyc_p4_b")
    rivs = _make_slotted_screw_head(-11.5, 0.0, 2.8, 3.8, 7.8, 20.0, 22) + _make_slotted_screw_head(11.5, 0.0, 2.8, 3.8, 7.8, -20.0, 22)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + rivs), "stitch", 38.0, 18.0, z_floor_avail=5.2)
    return _ground_manifold(body)


# ===========================================================================
# C028 — PIPER WHEEL (Sons of Calydon — Steeltusk)
# ===========================================================================
def c028_h01_curved_retro_trucker_goggles() -> mf.Manifold:
    """
    Piper Wheel's Retro Open-Lens Steeltusk Trucker Goggles (`170 x 72 mm` wide aviator arc, `IPD = 64.0 mm`).
    Oversized retro teardrop-aviator open lens barrels centered strictly at `X = ±32.0 mm` (2/2 OPEN
    lenses raycast-verified 0% plugged!), top brass breather hood scoops, chunky hinged dual-rivet
    nose saddle, and wide cantilevered chrome buckle-ear side mounts + 2 underside elastic bridges!
    Silhouette is wide-flared teardrop aviator (`170 x 72 mm`), completely distinct from Soldier 11
    (`139 x 58 mm` circular), Grace (`139 x 46 mm` octagonal), and Lucy (`148 x 88 mm` spiked crown)!
    """
    ipd_half = 32.0

    # Oversized retro teardrop-aviator outer & inner lens contours centered around X = +32 mm!
    # Taller flared teardrop barrels + huge open apertures + tall peaked brow scoops (distinct from Burnice C005-H01!)
    td_out = _subdivide_polygon(_ensure_ccw(np.array([
        [ipd_half - 24.5, 12.0], [ipd_half - 15.0, 26.5], [ipd_half + 4.0, 30.5],
        [ipd_half + 25.0, 23.0], [ipd_half + 30.0, 4.0], [ipd_half + 23.0, -24.0],
        [ipd_half + 4.0, -37.0], [ipd_half - 16.0, -30.0], [ipd_half - 25.5, -9.0],
    ], dtype=np.float64)), max_edge=2.4)
    td_in = _subdivide_polygon(_ensure_ccw(np.array([
        [ipd_half - 18.5, 9.0], [ipd_half - 11.5, 20.0], [ipd_half + 3.5, 23.0],
        [ipd_half + 18.5, 17.0], [ipd_half + 22.5, 2.5], [ipd_half + 17.0, -18.0],
        [ipd_half + 3.0, -28.0], [ipd_half - 12.0, -22.5], [ipd_half - 19.0, -6.5],
    ], dtype=np.float64)), max_edge=2.4)

    cup_r = _beveled_poly(td_out, z_thick=14.0, bevel=2.1, bot_bevel=0.50, name="pip_gog_cup")
    bore_r = _beveled_poly(td_in, z_thick=22.0, bevel=0.8, z_base=-3.0, bot_bevel=0.0, name="pip_gog_bore")
    chrome_lip_r = _make_fluted_border_ring(td_out, ring_w=5.2, z_foot=9.0, z_rim_in=15.6, z_rim_out=15.8, z_floor=13.8, n_u=18, max_edge=2.4, name="pip_gog_lip")

    # Tall trucker-goggle twin peaked brass breather scoop hoods crowning each lens up to Y = +40 mm!
    scoop_r = _chamfered_box(22.0, 15.0, 8.6, bevel=1.5, cx=ipd_half + 3.0, cy=32.5, z0=4.5)
    scoop_vents_r = union_all([
        _chamfered_box(2.4, 9.0, 2.8, bevel=0.3, cx=ipd_half - 3.0 + k * 4.0, cy=33.0, z0=11.0)
        for k in range(4)
    ])

    # Wide cantilevered leather-strap buckle ear extending out to X = ±92 mm + heavy chrome lug nut!
    ear_r = _beveled_poly(
        _ensure_ccw(np.array([
            [ipd_half + 24.0, -12.0], [90.0, -14.0], [93.0, 0.0], [90.0, 14.0], [ipd_half + 24.0, 12.0],
        ], dtype=np.float64)),
        z_thick=7.4, bevel=1.35, bot_bevel=0.40, name="pip_gog_ear",
    )
    lug_r = _make_knurled_cylinder(ipd_half + 42.0, 0.0, 2.5, 6.2, 8.2, n_knurl=12)
    rivs_r = union_all([
        make_domed_bead_mm(rx, ry, 2.1, 2.1, z_base=11.0, z_foot=14.6, z_peak=16.4, n_ang=20, n_rad=7)
        for (rx, ry) in [(ipd_half - 19.0, 15.0), (ipd_half + 22.0, 14.0), (ipd_half + 21.0, -16.0), (ipd_half - 17.0, -19.0)]
    ])

    # Chunky arched central trucker leather-hinge nose bridge
    bridge = _beveled_poly(
        _ensure_ccw(np.array([
            [-15.0, 18.0], [0.0, 23.0], [15.0, 18.0], [15.0, 3.0], [6.5, 6.5], [-6.5, 6.5], [-15.0, 3.0],
        ], dtype=np.float64)),
        z_thick=10.6, bevel=1.6, bot_bevel=0.45, name="pip_gog_br",
    )
    br_bolts = _make_slotted_screw_head(-6.0, 13.5, 2.8, 7.0, 12.2, 20.0, 24) + _make_slotted_screw_head(6.0, 13.5, 2.8, 7.0, 12.2, -20.0, 24)

    flat = clip_flat_back_mm(mirror_x_union((cup_r - bore_r) + chrome_lip_r + (scoop_r - scoop_vents_r) + ear_r + lug_r + rivs_r) + bridge + br_bolts)
    brs = [
        _make_clean_underside_bridge(-78.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(78.0, 0.0, tun_w=12.0, tun_h=2.8, length=9.6, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=83.0, r_vert=142.0, bridges=None, max_edge_mm=2.2)


def c028_h02_steeltusk_winged_wheel_cap_badge() -> mf.Manifold:
    """Piper Wheel's Steeltusk Upswept Open-Feather Winged-Wheel Cap Badge (154 x 76 mm dramatic V-wings, flat Z=0)."""
    # Dramatic upswept 3-feather split turbo wings flaring HIGH up to (±77, +40) with open gaps between feathers!
    f1 = _beveled_poly(_ensure_ccw(np.array([[18.0, 14.0], [77.0, 40.0], [66.0, 22.0], [18.0, 4.0]], dtype=np.float64)), z_thick=6.8, bevel=1.3, bot_bevel=0.35, name="pip_f1")
    f2 = _beveled_poly(_ensure_ccw(np.array([[18.0, 2.0], [66.0, 14.0], [56.0, 0.0], [18.0, -7.0]], dtype=np.float64)), z_thick=6.6, bevel=1.25, bot_bevel=0.35, name="pip_f2")
    f3 = _beveled_poly(_ensure_ccw(np.array([[16.0, -9.0], [52.0, -8.0], [42.0, -22.0], [14.0, -18.0]], dtype=np.float64)), z_thick=6.4, bevel=1.2, bot_bevel=0.35, name="pip_f3")
    f_ribs_r = union_all([
        clip_flat_back_mm(_make_curved_ribbon_pair(
            [(20.0, y0 + 2.5), (44.0, y1 + 2.5), (x_tip, y_tip + 1.8)],
            [(20.0, y0 - 2.0), (44.0, y1 - 2.0), (x_tip, y_tip - 1.8)],
            z_foot=5.4, z_peak=9.8, sharpness=0.68, n_s=24, n_u=12, z_base=2.0, name=f"pip_fr_{idx}",
        ))
        for idx, (y0, y1, x_tip, y_tip) in enumerate([(9.0, 21.0, 68.0, 32.0), (-2.5, 4.0, 58.0, 7.0), (-13.0, -13.0, 44.0, -14.0)])
    ])

    # Central heavy Steeltusk tire-tread spoked wheel (r = 28 mm, with 5 TRUE pierced hot-rod spoke windows!)
    tread = _beveled_poly(_gear_polygon(16, 24.0, 28.0, tooth_frac=0.52), z_thick=8.2, bevel=1.1, bot_bevel=0.40, name="pip_tire")
    rim_ring = _make_fluted_border_ring(_poly_circle(0.0, 0.0, 23.8, 23.8, n=48), ring_w=4.4, z_foot=5.5, z_rim_in=11.4, z_rim_out=11.6, z_floor=9.6, n_u=20, max_edge=2.0, name="pip_rim")
    # 5 pierced spoke cutouts between hot-rod spokes around central solid hub!
    spoke_holes = union_all([
        mf.Manifold.cylinder(16.0, 4.6, 4.6, circular_segments=24)
        .translate([14.2 * math.cos(math.radians(k * 72.0 + 36.0)), 14.2 * math.sin(math.radians(k * 72.0 + 36.0)), -3.0])
        for k in range(5)
    ])
    hub = _make_knurled_cylinder(0.0, 0.0, 5.4, 8.6, 6.4, n_knurl=10)
    cap = _make_slotted_screw_head(0.0, 0.0, 4.8, 9.6, 13.8, 0.0, 28)

    body = clip_flat_back_mm(mirror_x_union(f1 + f2 + f3 + f_ribs_r) + (tread - spoke_holes) + rim_ring + hub + cap)
    body = _apply_safe_rear_mount(body, "magnet", 154.0, 76.0, z_floor_avail=6.0, cy_hint=0.0)
    return _ground_manifold(body)


def c028_h03_chrome_exhaust_pipe_belt_buckle() -> mf.Manifold:
    """Piper Wheel's Open-Header Twin Chrome Exhaust-Pipe Belt Buckle (158 x 78 mm open-gap twin stacks, flat Z=0)."""
    # Twin dramatically staggered curved chrome diesel exhaust pipes with WIDE OPEN negative space between them!
    p1_L = [(-74.0, 14.0), (-20.0, 24.0), (36.0, 28.0), (76.0, 40.0)]
    p1_R = [(-70.0, 1.0), (-16.0, 10.0), (38.0, 13.0), (70.0, 23.0)]
    p2_L = [(-66.0, -13.0), (-10.0, -11.0), (42.0, -7.0), (72.0, 1.0)]
    p2_R = [(-72.0, -28.0), (-14.0, -26.0), (38.0, -22.0), (66.0, -16.0)]
    pipe1 = clip_flat_back_mm(_make_curved_ribbon_pair(p1_L, p1_R, z_foot=5.4, z_peak=14.6, sharpness=0.58, n_s=44, n_u=16, z_base=0.0, name="pip_p1"))
    pipe2 = clip_flat_back_mm(_make_curved_ribbon_pair(p2_L, p2_R, z_foot=5.4, z_peak=14.6, sharpness=0.58, n_s=44, n_u=16, z_base=0.0, name="pip_p2"))

    # Twin forged exhaust-pipe U-clamps uniting the two pipes at X = ±34 mm (leaving a huge OPEN window between clamps!)
    clamp_l = _chamfered_box(15.0, 58.0, 13.0, bevel=1.8, cx=-34.0, cy=-1.0, z0=0.0)
    clamp_r = _chamfered_box(15.0, 58.0, 13.0, bevel=1.8, cx=34.0, cy=4.0, z0=0.0)
    center_strap = _chamfered_box(30.0, 56.0, 9.2, bevel=1.5, cx=0.0, cy=1.0, z0=0.0)
    center_med = _make_knurled_cylinder(0.0, 1.0, 6.4, 13.0, 8.2, n_knurl=14)
    center_screw = _make_slotted_screw_head(0.0, 1.0, 6.8, 12.0, 17.4, 25.0, 32)
    # 4 revolved slotted manifold clamp bolts + twin chrome exhaust tip rings!
    bolts = union_all([
        _make_slotted_screw_head(bx, by, 3.2, 9.8, 15.2, 20.0, 24)
        for (bx, by) in [(-34.0, 19.0), (-34.0, -20.0), (34.0, 23.0), (34.0, -15.0)]
    ])
    tips = (
        _make_pierced_ring_toroid(72.0, 31.5, r_in=4.0, r_out=8.6, z_base=0.0, z_top=11.0, n_seg=32)
        + _make_pierced_ring_toroid(68.0, -7.5, r_in=4.0, r_out=8.6, z_base=0.0, z_top=11.0, n_seg=32)
    )

    body = clip_flat_back_mm(pipe1 + pipe2 + clamp_l + clamp_r + center_strap + center_med + center_screw + bolts + tips)
    body = _apply_safe_rear_mount(body, "magnet", 158.0, 78.0, z_floor_avail=7.0, cy_hint=1.0)
    return _ground_manifold(body)


def c028_h04_curved_riveted_mechanic_wrist_cuff() -> mf.Manifold:
    """Piper Wheel's Open-Window Twin-Buckle Curved Mechanic Wrist Cuff (134 x 72 mm flared twin-ring strap arc)."""
    # Dramatic flared twin-strap mechanic cuff with HUGE open windows + protruding top/bottom exhaust-bolt tabs + twin side D-rings!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-58.0, 32.0], [-36.0, 32.0], [-18.0, 22.0], [0.0, 36.0], [18.0, 22.0], [36.0, 32.0], [58.0, 32.0],
        [58.0, -32.0], [36.0, -32.0], [18.0, -22.0], [0.0, -36.0], [-18.0, -22.0], [-36.0, -32.0], [-58.0, -32.0],
    ], dtype=np.float64)), max_edge=2.8)
    plate = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.40, name="pip_cuff_pl")
    # 2 HUGE pierced oblong strap windows separating upper & lower riveted leather bands!
    win_r = _beveled_slot_cutter(32.0, 28.0, 12.0, bevel=0.85, cx=31.0, cy=0.0, z0=-1.0)
    # Twin protruding circular chrome strap-buckle rings flanking at X = ±63 mm!
    side_ring_r = _make_pierced_ring_toroid(62.0, 0.0, r_in=9.0, r_out=14.8, z_base=0.0, z_top=6.6, n_seg=36)

    strap_top = _chamfered_box(110.0, 8.8, 3.6, bevel=0.85, cx=0.0, cy=25.0, z0=4.6)
    strap_bot = _chamfered_box(110.0, 8.8, 3.6, bevel=0.85, cx=0.0, cy=-25.0, z0=4.6)
    center_lug = _beveled_poly(_poly_regular(6, 17.5, 17.5, 30.0), z_thick=9.8, bevel=1.5, z_base=2.2, bot_bevel=0.0, name="pip_cuff_hex")
    lug_cap = _make_slotted_screw_head(0.0, 0.0, 8.8, 7.6, 13.0, 15.0, 32)
    rivs = union_all([
        make_domed_bead_mm(sx * rx, sy * 25.0, 2.7, 2.7, z_base=5.8, z_foot=8.2, z_peak=10.4, n_ang=20, n_rad=7)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for rx in (24.0, 48.0)
    ])

    flat = clip_flat_back_mm((plate - mirror_x_union(win_r)) + mirror_x_union(side_ring_r) + strap_top + strap_bot + center_lug + lug_cap + rivs)
    brs = [
        _make_clean_underside_bridge(-51.0, 0.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(51.0, 0.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=56.0, r_vert=170.0, bridges=None, max_edge_mm=2.4)


def c028_p01_overalls_brass_suspender_buckle() -> mf.Manifold:
    """Piper Wheel's Mechanic Overalls Brass Suspender Bib Buckle (46 x 40 mm, pierced)."""
    outer = _poly_rounded_rect(46.0, 40.0, 7.0, n_arc=6)
    base = _beveled_poly(outer, z_thick=7.0, bevel=1.2, bot_bevel=0.40, name="pip_p1_b")
    h1 = _beveled_slot_cutter(30.0, 9.5, 12.0, bevel=0.8, cx=0.0, cy=9.0, z0=-2.0)
    h2 = _beveled_slot_cutter(30.0, 9.5, 12.0, bevel=0.8, cx=0.0, cy=-9.0, z0=-2.0)
    rivs = _hex_bolt_boss(-18.0, 0.0, 2.2, 4.5, 8.2) + _hex_bolt_boss(18.0, 0.0, 2.2, 4.5, 8.2)
    return _ground_manifold(clip_flat_back_mm((base - h1 - h2) + rivs))


def c028_p02_steeltusk_lugnut_hex_stud() -> mf.Manifold:
    """Piper Wheel's Machined Hex Lug-Nut Jacket Stud (24 mm across, rear stitch tunnel)."""
    base = _beveled_poly(_poly_regular(6, 13.0, 13.0, 0.0), z_thick=5.8, bevel=1.1, bot_bevel=0.35, name="pip_p2_b")
    cap = _make_slotted_screw_head(0.0, 0.0, 6.2, 4.2, 8.8, 30.0, 24)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + cap), "stitch", 24.0, 24.0, z_floor_avail=5.4)
    return _ground_manifold(body)


def c028_p03_trucker_cap_side_rivet_pin() -> mf.Manifold:
    """Piper Wheel's Winged-Bolt Cap Side Ornament Pin (34 x 22 mm, rear magnet pocket)."""
    poly = _ensure_ccw(np.array([[-17.0, 5.0], [-6.0, 11.0], [6.0, 11.0], [17.0, 5.0], [13.0, -9.0], [-13.0, -9.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.2, bevel=0.95, bot_bevel=0.30, name="pip_p3_b")
    bolt = _hex_bolt_boss(0.0, 1.0, 4.4, 3.6, 8.2)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + bolt), "magnet", 34.0, 22.0, z_floor_avail=4.8)
    return _ground_manifold(body)


def c028_p04_mechanic_keychain_wrench_fob() -> mf.Manifold:
    """Piper Wheel's Mini Spanner Wrench Keychain Fob (58 x 22 mm, jump-ring eyelet)."""
    bar = _chamfered_box(38.0, 9.0, 5.4, bevel=0.9, cx=0.0, cy=0.0, z0=0.0)
    jaw = _beveled_poly(_poly_circle(21.0, 0.0, 11.0, 11.0, n=32), z_thick=6.2, bevel=1.0, bot_bevel=0.35, name="pip_p4_j")
    cut = _chamfered_box(13.0, 8.5, 10.0, bevel=0.6, cx=26.5, cy=0.0, z0=-1.5)
    eye = make_jump_ring_eyelet(-22.0, 0.0, outer_r=6.8, hole_r=3.2, z_base=-0.4, z_top=5.4)
    return _ground_manifold(clip_flat_back_mm(bar + (jaw - cut) + eye))


def c028_p05_steeltusk_jacket_gear_emblem() -> mf.Manifold:
    """Piper Wheel's Steeltusk Machined Gear-Wheel Jacket Shoulder Patch (52 mm dia, rear Ø8x2 magnet pocket)."""
    gear = _beveled_poly(_gear_polygon(12, 21.5, 26.0, tooth_frac=0.48), z_thick=7.4, bevel=1.35, bot_bevel=0.40, name="pip_p5_g")
    rim = _make_fluted_border_ring(_poly_circle(0.0, 0.0, 20.5, 20.5, n=44), ring_w=3.8, z_foot=4.6, z_rim_in=10.2, z_rim_out=10.4, z_floor=8.4, n_u=18, max_edge=2.0, name="pip_p5_r")
    hub = _make_knurled_cylinder(0.0, 0.0, 5.2, 8.8, 6.2, n_knurl=12)
    screw = _make_slotted_screw_head(0.0, 0.0, 5.0, 9.0, 13.0, 20.0, 28)
    body = _apply_safe_rear_mount(clip_flat_back_mm(gear + rim + hub + screw), "magnet", 52.0, 52.0, z_floor_avail=6.8)
    return _ground_manifold(body)


# ===========================================================================
# C029 — PULCHRA FELLINI (Sons of Calydon — Mercenary)
# ===========================================================================
def c029_h01_feline_lower_face_mask(with_rig: bool = True) -> mf.Manifold:
    """
    Pulchra Fellini's Sleek Feline Lower-Face Tactical Mercenary Mask (`166 x 90 mm` deep-V arc).
    Anatomical ergonomics (`IPD = 64.0 mm`):
      - High pointed feline nose-bridge ridge (`X = 0, Y = +36 mm`) dropping sharply into deep
        concave under-eye cheekbone scallops (`Y <= +9.5 mm` across `X in [±15, ±52]`), keeping
        `>= 12 mm` vertical margin below the mannequin eye openings -> `0.00 mm²` eye intrusion!
      - Wide swept feline cheek-fin armor plates (`X = ±83 mm`) with triple angled whisker-vent
        louvers, angular cat-muzzle spine & twin side intake pods, sharp tapered V-chin (`Y = -52 mm`).
      - Clean shell (`with_rig=False`): `genus = 0`.
      - Rigged (`with_rig=True`): adds EXACTLY 2 pre-slotted underside temple elastic bridges ->
        `genus = 2` (exact +2 genus lock) & `0.0000 mm` front poke!
    """
    # Dramatic deep-V lynx/feline-wing lower-face silhouette (deep under-eye scoop to Y=+1 mm + high outer lynx-cheek wings!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 36.0], [10.0, 18.0], [22.0, 2.0], [42.0, 1.0], [64.0, 20.0],
        [88.0, 24.0], [82.0, -14.0], [56.0, -26.0], [26.0, -40.0], [11.0, -54.0],
        [0.0, -60.0],
        [-11.0, -54.0], [-26.0, -40.0], [-56.0, -26.0], [-82.0, -14.0], [-88.0, 24.0],
        [-64.0, 20.0], [-42.0, 1.0], [-22.0, 2.0], [-10.0, 18.0],
    ], dtype=np.float64)), max_edge=2.4)

    # Thick 5.8 mm ergonomic shell so 1.4 mm underside bridges have 0.0000 mm front poke!
    shell = _beveled_poly(outer, z_thick=5.8, bevel=1.55, bot_bevel=0.45, center_peak_add=0.5, name="pul_mask_shell")
    # Sculpted C^2 brow-cheek & lower jawline armor trim ribbons seated strictly inside carapace (genus=0 clean shell!)
    ub_L = [(2.0, 27.0), (14.0, 7.5), (32.0, -2.5), (56.0, 7.5), (76.0, 13.0)]
    ub_R = [(2.0, 21.0), (14.0, 2.0), (32.0, -8.5), (56.0, 1.5), (73.0, 6.0)]
    jb_L = [(5.0, -47.0), (26.0, -32.0), (54.0, -18.0), (74.0, -6.0)]
    jb_R = [(5.0, -53.0), (28.0, -37.0), (56.0, -23.0), (77.0, -10.5)]
    bezel = mirror_x_union(
        clip_flat_back_mm(_make_curved_ribbon_pair(ub_L, ub_R, z_foot=4.2, z_peak=8.4, sharpness=0.68, n_s=36, n_u=14, z_base=0.0, name="pul_ub_r"))
        + clip_flat_back_mm(_make_curved_ribbon_pair(jb_L, jb_R, z_foot=4.2, z_peak=8.2, sharpness=0.68, n_s=32, n_u=14, z_base=0.0, name="pul_jb_r"))
    )

    # Forward-sculpted sharp feline muzzle snout ridge + nose keel (zero flat box!)
    muzzle_o = _ensure_ccw(np.array([
        [0.0, 29.0], [12.0, 14.0], [22.0, -6.0], [16.0, -32.0], [0.0, -45.0],
        [-16.0, -32.0], [-22.0, -6.0], [-12.0, 14.0],
    ], dtype=np.float64))
    muzzle_m = muzzle_o * 0.72
    muzzle_t = muzzle_o * 0.45
    muzzle = make_prism_from_rings(
        rings_xy=[muzzle_o, muzzle_o, muzzle_m, muzzle_t],
        rings_z=[0.0, 4.8, 11.4, 14.6],
        close_bot_pt=[0.0, -8.0, 0.0],
        close_top_pt=[0.0, -8.0, 15.0],
        name="pul_muzzle",
    )
    # Sharp feline nose-bridge sculptural keel down center
    keel_L = [(0.0, 32.0), (-5.2, 10.0), (-4.2, -16.0), (0.0, -44.0)]
    keel = clip_flat_back_mm(_make_curved_ribbon_pair(
        keel_L, [(-x, y) for x, y in keel_L], z_foot=9.0, z_peak=16.2, sharpness=0.76, n_s=36, n_u=14, z_base=3.0, name="pul_keel",
    ))

    # Triple feline whisker-gill intake louver grooves on each cheek wing + angular amber side intake pods!
    whisker_r = union_all([
        _chamfered_box(16.5 - k * 1.5, 2.3, 2.4, bevel=0.32, cx=0.0, cy=0.0, z0=4.8)
        .rotate([0.0, 0.0, -14.0 + k * 4.0])
        .translate([57.5 - k * 1.5, -2.5 - k * 4.6, 0.0])
        for k in range(3)
    ])
    pod_r = _beveled_poly(
        _ensure_ccw(np.array([[22.0, -4.0], [40.0, 2.0], [45.0, -14.0], [32.0, -28.0], [20.0, -22.0]], dtype=np.float64)),
        z_thick=10.6, bevel=1.65, z_base=0.5, bot_bevel=0.0, name="pul_pod_r",
    )
    pod_vents_r = union_all([
        _chamfered_box(13.0, 2.2, 2.6, bevel=0.30, cx=0.0, cy=0.0, z0=9.2)
        .rotate([0.0, 0.0, -12.0])
        .translate([32.0, -7.0 - k * 5.2, 0.0])
        for k in range(3)
    ])
    bolts_r = _hex_bolt_boss(62.0, 2.0, 2.4, 4.0, 8.6) + _hex_bolt_boss(54.0, -16.0, 2.4, 4.0, 8.6)

    flat = clip_flat_back_mm(
        (shell - mirror_x_union(whisker_r)) + bezel + muzzle + keel + mirror_x_union((pod_r - pod_vents_r) + bolts_r)
    )

    if with_rig:
        # EXACTLY 2 clean pre-slotted underside temple strap bridges strictly inside solid cheek wings!
        brs = [
            _make_clean_underside_bridge(-66.0, -4.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="y", base_embed=1.4),
            _make_clean_underside_bridge(66.0, -4.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="y", base_embed=1.4),
        ]
        flat = union_all([flat] + brs)

    return apply_mw99_dome_wrap(flat, r_horiz=74.5, r_vert=115.0, bridges=None, max_edge_mm=2.0)


def c029_h02_notched_crossclaw_chest_clasp() -> mf.Manifold:
    """Pulchra Fellini's Notched X-Crossed Feline Claw-Blade Chest Clasp (106 x 84 mm pierced X-claw, flat Z=0)."""
    # Sweeping aggressive crossed feline talon-blade arms forming a dramatic X silhouette!
    arm_a = _subdivide_polygon(_ensure_ccw(np.array([
        [-52.0, 35.4], [-25.6, 41.0], [10.0, 8.2], [52.0, -33.2], [33.6, -42.0], [0.0, -10.2], [-41.6, 23.8],
    ], dtype=np.float64)), max_edge=2.2)
    arm_b = arm_a.copy()
    arm_b[:, 0] = -arm_b[:, 0]
    arm_b = _ensure_ccw(arm_b)

    blade_a = _beveled_poly(arm_a, z_thick=7.4, bevel=1.55, bot_bevel=0.0, name="pul_claw_a")
    blade_b = _beveled_poly(arm_b, z_thick=7.4, bevel=1.55, bot_bevel=0.0, name="pul_claw_b")

    # Raised sculpted dorsal talon spine ridges along both crossed blades!
    sp_a_L = [(-44.0, 33.0), (-14.0, 12.0), (14.0, -10.0), (42.0, -34.0)]
    sp_a_R = [(-38.0, 26.0), (-8.0, 5.0), (8.0, -17.0), (36.0, -38.0)]
    spine_a = clip_flat_back_mm(_make_curved_ribbon_pair(sp_a_L, sp_a_R, z_foot=5.8, z_peak=10.8, sharpness=0.72, n_s=32, n_u=12, z_base=2.0, name="pul_sp_a"))
    spine_b = spine_a.mirror([1.0, 0.0, 0.0])

    # Aggressive serration notches bitten into outer blade edges + central mechanical amber pivot medallion!
    notch_r = union_all([
        _chamfered_box(5.0, 8.0, 12.0, bevel=0.45, cx=0.0, cy=0.0, z0=-1.0)
        .rotate([0.0, 0.0, ang])
        .translate([nx, ny, 0.0])
        for (nx, ny, ang) in [(17.0, 33.0, -48.0), (35.0, -18.0, 45.0)]
    ])
    core_ring = _make_fluted_border_ring(_poly_circle(0.0, 0.0, 18.0, 18.0, n=44), ring_w=4.2, z_foot=4.8, z_rim_in=11.4, z_rim_out=11.6, z_floor=9.6, n_u=20, max_edge=2.0, name="pul_x_core")
    core_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 10.5, 10.5, z_base=6.0, z_girdle=10.2, z_apex=13.6)
    bolts = union_all([
        _hex_bolt_boss(sx * 16.5, sy * 16.5, 2.3, 5.0, 9.6)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])

    body = clip_flat_back_mm(((blade_a + blade_b) - mirror_x_union(notch_r)) + spine_a + spine_b + core_ring + core_gem + bolts)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 106.0, 84.0, z_floor_avail=6.6, cy_hint=0.0)
    return _ground_manifold(body)


def c029_h03_revolver_cylinder_belt_buckle() -> mf.Manifold:
    """Pulchra Fellini's 6-Chamber Pierced Revolver Cylinder Utility Belt Buckle (118 x 88 mm, flat Z=0)."""
    # Scalloped 6-fluted revolver drum (R = 44 mm) flanked by twin angular quick-draw belt brackets!
    ang = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
    r_drum = 41.5 + 3.2 * np.cos(6.0 * ang)
    drum_poly = _ensure_ccw(np.column_stack([r_drum * np.cos(ang), r_drum * np.sin(ang)]))
    drum = _beveled_poly(drum_poly, z_thick=10.6, bevel=1.8, bot_bevel=0.45, name="pul_rev_drum")
    drum_rim = _make_fluted_border_ring(drum_poly, ring_w=4.4, z_foot=6.2, z_rim_in=12.4, z_rim_out=12.6, z_floor=10.6, n_u=18, max_edge=2.2, name="pul_rev_rim")

    # 6 TRUE PIERCED revolver chambers at r = 24.5 mm around the cylinder + chamfered bullet-rim rings!
    chambers = []
    ch_rings = []
    for k in range(6):
        a = math.radians(k * 60.0 + 30.0)
        cx, cy = 24.5 * math.cos(a), 24.5 * math.sin(a)
        chambers.append(mf.Manifold.cylinder(18.0, 7.6, 7.6, circular_segments=32).translate([cx, cy, -3.0]))
        ch_rings.append(_make_pierced_ring_toroid(cx, cy, r_in=7.2, r_out=10.8, z_base=8.2, z_top=12.4, n_seg=32))

    # Central knurled ejector-star spindle boss
    center_hub = _make_knurled_cylinder(0.0, 0.0, 5.5, 11.2, 7.4, n_knurl=12)
    center_pin = _make_slotted_screw_head(0.0, 0.0, 5.6, 10.6, 14.8, 30.0, 28)

    # Twin flanking angular quick-draw holster strap wings with pierced webbing slots
    wing_r = _beveled_poly(
        _ensure_ccw(np.array([[34.0, -24.0], [59.0, -18.0], [59.0, 18.0], [34.0, 24.0]], dtype=np.float64)),
        z_thick=8.0, bevel=1.35, bot_bevel=0.40, name="pul_rev_wing",
    )
    slot_r = _beveled_slot_cutter(7.5, 24.0, 14.0, bevel=0.9, cx=49.5, cy=0.0, z0=-2.0)

    body = clip_flat_back_mm((drum + drum_rim - union_all(chambers)) + union_all(ch_rings) + center_hub + center_pin + mirror_x_union(wing_r - slot_r))
    body = _apply_safe_rear_mount(body, "magnet", 118.0, 88.0, z_floor_avail=8.0, cy_hint=0.0)
    return _ground_manifold(body)


def c029_h04_curved_mercenary_forearm_plate() -> mf.Manifold:
    """Pulchra Fellini's Flared Y-Elbow Pierced Mercenary Forearm Vambrace (108 x 182 mm flared claw-gauntlet arc)."""
    # Dramatic wide Y-flared elbow-wing vambrace tapering sharply down to a slender feline-claw wrist guard + huge open vents!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 64.0], [22.0, 74.0], [54.0, 91.0], [42.0, 44.0], [26.0, 18.0], [34.0, -10.0],
        [18.0, -38.0], [26.0, -64.0], [10.0, -78.0], [0.0, -91.0],
        [-10.0, -78.0], [-26.0, -64.0], [-18.0, -38.0], [-34.0, -10.0], [-26.0, 18.0],
        [-42.0, 44.0], [-54.0, 91.0], [-22.0, 74.0],
    ], dtype=np.float64)), max_edge=2.8)
    shell = _beveled_poly(outer, z_thick=6.0, bevel=1.5, bot_bevel=0.45, name="pul_vamb_sh")

    # 2 HUGE pierced upper wing vents + central diamond tactical vent cutout!
    vents_r = (
        _beveled_slot_cutter(10.0, 22.0, 12.0, bevel=0.75, cx=0.0, cy=0.0, z0=-1.0)
        .rotate([0.0, 0.0, -16.0])
        .translate([30.0, 56.0, 0.0])
    )
    vent_mid = _beveled_slot_cutter(12.0, 28.0, 12.0, bevel=0.75, cx=0.0, cy=-26.0, z0=-1.0)
    chevs = []
    for cy_o in (30.0, 4.0):
        ch_p = _ensure_ccw(np.array([
            [0.0, cy_o + 14.0], [20.0, cy_o + 22.0], [22.0, cy_o + 8.0], [0.0, cy_o - 6.0], [-22.0, cy_o + 8.0], [-20.0, cy_o + 22.0],
        ], dtype=np.float64))
        chevs.append(_beveled_poly(ch_p, z_thick=9.4, bevel=1.35, z_base=2.2, bot_bevel=0.0, name=f"pul_ch_{int(cy_o)}"))
    spine_L = [(0.0, 56.0), (-5.2, 24.0), (-4.5, -2.0)]
    spine = clip_flat_back_mm(_make_curved_ribbon_pair(
        spine_L, [(-x, y) for x, y in spine_L], z_foot=6.2, z_peak=11.8, sharpness=0.72, n_s=28, n_u=14, z_base=2.0, name="pul_vamb_sp",
    ))
    bolts = union_all([
        _make_slotted_screw_head(sx * bx, sy, 2.8, 4.8, 9.8, 25.0 * sx, 22)
        for sx in (-1.0, 1.0) for (bx, sy) in [(42.0, 74.0), (22.0, -10.0), (14.0, -60.0)]
    ])

    flat = clip_flat_back_mm((shell - mirror_x_union(vents_r) - vent_mid) + union_all(chevs) + spine + bolts)
    brs = [
        _make_clean_underside_bridge(0.0, 42.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(0.0, -62.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=60.0, r_vert=200.0, bridges=None, max_edge_mm=2.6)


def c029_p01_holster_quickrelease_clip() -> mf.Manifold:
    """Pulchra Fellini's Tactical Thigh-Holster Webbing Clip (46 x 30 mm, pierced)."""
    outer = _ensure_ccw(np.array([[-23.0, -10.0], [-16.0, -15.0], [16.0, -15.0], [23.0, -10.0], [23.0, 10.0], [16.0, 15.0], [-16.0, 15.0], [-23.0, 10.0]], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=7.4, bevel=1.2, bot_bevel=0.40, name="pul_p1_b")
    s1 = _beveled_slot_cutter(7.0, 20.0, 12.0, bevel=0.8, cx=-13.0, cy=0.0, z0=-2.0)
    s2 = _beveled_slot_cutter(7.0, 20.0, 12.0, bevel=0.8, cx=13.0, cy=0.0, z0=-2.0)
    boss = _hex_bolt_boss(0.0, 0.0, 4.2, 5.2, 9.2)
    return _ground_manifold(clip_flat_back_mm((base - s1 - s2) + boss))


def c029_p02_feline_claw_collar_tip() -> mf.Manifold:
    """Pulchra Fellini's Sharp Beveled Feline Talon Collar Tip (36 x 28 mm, rear magnet pocket)."""
    poly = _ensure_ccw(np.array([[-18.0, 14.0], [10.0, 10.0], [18.0, -14.0], [-4.0, -10.0], [-18.0, -2.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.4, bevel=1.1, bot_bevel=0.35, name="pul_p2_b")
    ridge = _chamfered_box(22.0, 3.2, 2.4, bevel=0.45, cx=0.0, cy=0.0, z0=4.6).rotate([0.0, 0.0, -24.0])
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + ridge), "magnet", 36.0, 28.0, z_floor_avail=5.0)
    return _ground_manifold(body)


def c029_p03_ammo_belt_shell_cap_stud() -> mf.Manifold:
    """Pulchra Fellini's Revolved Brass Revolver Cartridge-Rim Stud (20 mm dia, rear stitch tunnel)."""
    prof = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 2.8], [8.8, 3.4], [8.8, 5.4], [7.8, 6.4], [0.0, 6.4]], dtype=np.float64)
    base = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof)]), circular_segments=32)
    primer = make_domed_bead_mm(0.0, 0.0, 3.4, 3.4, z_base=5.0, z_foot=6.4, z_peak=7.6, n_ang=20, n_rad=6)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + primer), "stitch", 20.0, 20.0, z_floor_avail=5.2)
    return _ground_manifold(body)


def c029_p04_mercenary_strap_dring_loop() -> mf.Manifold:
    """Pulchra Fellini's Heavy Tactical Webbing Keeper D-Ring (36 x 30 mm, pierced)."""
    outer = _ensure_ccw(np.array([[-18.0, -15.0], [18.0, -15.0], [18.0, 2.0], [11.0, 15.0], [-11.0, 15.0], [-18.0, 2.0]], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.6, bevel=1.2, bot_bevel=0.40, name="pul_p4_b")
    inner = _ensure_ccw(np.array([[-11.0, -8.5], [11.0, -8.5], [11.0, 0.5], [6.5, 8.5], [-6.5, 8.5], [-11.0, 0.5]], dtype=np.float64))
    hole = _beveled_poly(inner, z_thick=12.0, bevel=0.5, z_base=-2.0, bot_bevel=0.0, name="pul_p4_h")
    return _ground_manifold(clip_flat_back_mm(base - hole))


# ===========================================================================
# C030 — SOLDIER 0 — ANBY (Silver Squad)
# ===========================================================================
def c030_h01_curved_winged_lightning_headphone_cup() -> mf.Manifold:
    """Soldier 0 - Anby's Winged Lightning-Bolt Hollow Acoustic Headphone Ear-Cup (96 x 134 mm tall winged arc)."""
    # Dramatic swept-wing asymmetric cyber-angelic Silver Squad headphone ear-cup with TRUE hollow acoustic ring!
    # Outer swept upper wing blade (flaring sharply up & back) + sleek tapered lower jaw fin!
    wing_up = _subdivide_polygon(_ensure_ccw(np.array([
        [-22.0, 20.0], [18.0, 32.0], [48.0, 66.0], [34.0, 42.0], [42.0, 32.0],
        [24.0, 14.0], [36.0, 6.0], [18.0, -10.0], [-20.0, -8.0],
    ], dtype=np.float64)), max_edge=2.4)
    wing_dn = _subdivide_polygon(_ensure_ccw(np.array([
        [-22.0, -16.0], [14.0, -14.0], [36.0, -48.0], [20.0, -64.0], [-6.0, -46.0], [-26.0, -34.0],
    ], dtype=np.float64)), max_edge=2.4)
    w_up_m = _beveled_poly(wing_up, z_thick=6.4, bevel=1.4, bot_bevel=0.40, name="s0a_hp_wup")
    w_dn_m = _beveled_poly(wing_dn, z_thick=6.2, bevel=1.35, bot_bevel=0.40, name="s0a_hp_wdn")

    # Stepped hollow revolved circular acoustic ear-cup barrel centered at (-10, 0) with pierced acoustic center!
    cup_cx, cup_cy = -10.0, 0.0
    cup_prof = np.array([
        [15.5, 0.0], [34.0, 0.0], [34.0, 8.2], [36.2, 10.0], [36.2, 13.4],
        [33.0, 16.5], [27.0, 18.6], [19.5, 18.6], [15.5, 14.8],
    ], dtype=np.float64)
    cup_ring = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(cup_prof)]), circular_segments=52).translate([cup_cx, cup_cy, 0.0])
    # Clear hollow bore punched through entire wing junction at acoustic center!
    bore_cut = mf.Manifold.cylinder(28.0, 15.2, 15.2, circular_segments=44).translate([cup_cx, cup_cy, -4.0])

    # Crisp gold lightning-bolt relief rib slashing across the upper wing + 4 radial acoustic grille ticks!
    bolt_poly = _ensure_ccw(np.array([
        [6.0, 14.0], [26.0, 38.0], [16.0, 38.0], [36.0, 56.0], [20.0, 31.0], [29.0, 31.0], [10.0, 9.0],
    ], dtype=np.float64))
    bolt_rib = _beveled_poly(bolt_poly, z_thick=10.6, bevel=1.1, z_base=3.0, bot_bevel=0.0, name="s0a_hp_bolt")
    ac_ticks = union_all([
        _chamfered_box(7.5, 2.8, 3.0, bevel=0.45, cx=24.5, cy=0.0, z0=16.8)
        .rotate([0.0, 0.0, a])
        .translate([cup_cx, cup_cy, 0.0])
        for a in (0.0, 60.0, 120.0, 180.0, 240.0, 300.0)
    ])
    rivs = union_all([
        _hex_bolt_boss(cup_cx + 28.5 * math.cos(math.radians(a)), cup_cy + 28.5 * math.sin(math.radians(a)), 2.0, 13.0, 19.2)
        for a in (30.0, 150.0, 210.0, 330.0)
    ])

    flat = clip_flat_back_mm(((w_up_m + w_dn_m) - bore_cut) + cup_ring + bolt_rib + ac_ticks + rivs)
    brs = [
        _make_clean_underside_bridge(-10.0, 24.5, tun_w=10.0, tun_h=2.5, length=8.8, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(-10.0, -24.5, tun_w=10.0, tun_h=2.5, length=8.8, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=76.0, r_vert=128.0, bridges=None, max_edge_mm=2.1)


def c030_h02_silversquad_twinblade_chest_emblem() -> mf.Manifold:
    """Soldier 0 - Anby's Silver Squad Crossed Twin-Blade X-Wing Chest Emblem (156 x 92 mm open X-blades, flat Z=0)."""
    # Dramatic open-angle twin crossed Silver Squad combat blades flaring to (±78, ±46) with deep negative space!
    blade_a = _beveled_poly(_ensure_ccw(np.array([
        [-78.0, 38.0], [-56.0, 46.0], [18.0, 6.0], [74.0, -30.0], [54.0, -44.0], [-14.0, -6.0],
    ], dtype=np.float64)), z_thick=6.8, bevel=1.45, bot_bevel=0.40, name="s0a_xb_a")
    blade_b = blade_a.mirror([1.0, 0.0, 0.0])

    # Sculpted twin blade fuller spine keels + sleek horizontal upper wing-tips!
    sp_L = [(-66.0, 38.0), (-18.0, 14.0), (18.0, -4.0), (62.0, -32.0)]
    sp_R = [(-62.0, 32.0), (-14.0, 8.0), (14.0, -10.0), (56.0, -38.0)]
    sp_a = clip_flat_back_mm(_make_curved_ribbon_pair(sp_L, sp_R, z_foot=5.2, z_peak=10.8, sharpness=0.76, n_s=32, n_u=14, z_base=1.6, name="s0a_sp_a"))
    sp_b = sp_a.mirror([1.0, 0.0, 0.0])

    # Central hexagonal Silver Squad "0" tactical crest ring + solid backing hub + deeply embedded "0" + slotted rivets!
    hex_hub = _beveled_poly(_poly_regular(6, 23.0, 25.0, phase_deg=90.0), z_thick=7.0, bevel=1.35, bot_bevel=0.40, name="s0a_hex_h")
    hex_ring = _make_fluted_border_ring(_poly_regular(6, 23.0, 25.0, phase_deg=90.0), ring_w=4.4, z_foot=4.6, z_rim_in=11.4, z_rim_out=11.6, z_floor=9.6, n_u=20, max_edge=2.6, name="s0a_hex_r")
    txt_zero = _make_extruded_text("0", font_size=22.0, height=4.2, max_w=16.0, max_h=20.0).translate([0.0, 0.0, 5.6])
    studs = union_all([
        _make_slotted_screw_head(sx * 36.0, sy * 18.0, 2.8, 5.2, 9.8, 30.0 * sx, 24)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
    ])

    body = clip_flat_back_mm(blade_a + blade_b + sp_a + sp_b + hex_hub + hex_ring + txt_zero + studs)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 156.0, 92.0, z_floor_avail=6.0, cy_hint=0.0)
    return _ground_manifold(body)


def c030_h03_triangular_speedharness_qr_buckle() -> mf.Manifold:
    """Soldier 0 - Anby's Triangular Quick-Release Speed-Harness Buckle (94 x 86 mm delta triangle, flat Z=0)."""
    # Bold equilateral Silver Squad delta-triangle chassis (point down!) with 3 pierced webbing slots along all 3 sides!
    tri_out = _subdivide_polygon(_ensure_ccw(np.array([
        [-47.0, 32.0], [-40.0, 42.0], [40.0, 42.0], [47.0, 32.0], [8.0, -44.0], [-8.0, -44.0],
    ], dtype=np.float64)), max_edge=2.4)
    base = _beveled_poly(tri_out, z_thick=8.0, bevel=1.6, bot_bevel=0.45, name="s0a_tri_b")
    rim = _make_fluted_border_ring(tri_out, ring_w=4.8, z_foot=4.8, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.8, n_u=20, max_edge=2.4, name="s0a_tri_r")

    # 3 pierced harness-webbing anchor slots parallel to each triangle edge!
    s_top = _beveled_slot_cutter(44.0, 8.2, 14.0, bevel=0.9, cx=0.0, cy=30.0, z0=-2.0)
    s_right = _beveled_slot_cutter(38.0, 7.6, 14.0, bevel=0.9, cx=0.0, cy=0.0, z0=-2.0).rotate([0.0, 0.0, 62.0]).translate([22.0, -6.0, 0.0])
    s_left = s_right.mirror([1.0, 0.0, 0.0])

    # Central quick-release triangular push-button boss with revolved locking dial, domed core & 3 corner slotted screws!
    qr_poly = _ensure_ccw(np.array([[-17.0, 14.0], [17.0, 14.0], [0.0, -18.0]], dtype=np.float64))
    qr_btn = _beveled_poly(qr_poly, z_thick=11.8, bevel=1.5, z_base=3.0, bot_bevel=0.0, name="s0a_qr_btn")
    qr_ring = _make_fluted_border_ring(_poly_circle(0.0, 3.0, 11.4, 11.4, n=40), ring_w=3.0, z_foot=8.6, z_rim_in=13.4, z_rim_out=13.6, z_floor=11.8, n_u=18, max_edge=2.0, name="s0a_qr_ring")
    qr_dome = make_domed_bead_mm(0.0, 3.0, 6.8, 6.8, z_base=9.6, z_foot=12.0, z_peak=15.0, n_ang=28, n_rad=9)
    bolts = union_all([
        _make_slotted_screw_head(bx, by, 3.1, 6.2, 11.4, ang, 28)
        for (bx, by, ang) in [(-34.0, 32.0, 25.0), (34.0, 32.0, -25.0), (0.0, -33.0, 0.0)]
    ])

    body = clip_flat_back_mm((base + rim - s_top - s_right - s_left) + qr_btn + qr_ring + qr_dome + bolts)
    body = _apply_safe_rear_mount(body, "magnet", 94.0, 86.0, z_floor_avail=7.0, cy_hint=2.0)
    return _ground_manifold(body)


def c030_h04_curved_slotted_wrist_bladeguard() -> mf.Manifold:
    """Soldier 0 - Anby's Asymmetric Swept-Wing Open-Frame Wrist Blade-Guard (132 x 176 mm giant open-wing fin arc)."""
    # Dramatic asymmetric swept lightning-wing blade guard projecting out to X=+94 with HUGE pierced triangular wing aperture!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-14.0, 88.0], [16.0, 60.0], [94.0, 62.0], [42.0, 12.0], [72.0, -18.0], [12.0, -42.0],
        [-8.0, -88.0], [-26.0, -52.0], [-36.0, -4.0], [-30.0, 54.0],
    ], dtype=np.float64)), max_edge=2.8)
    shell = _beveled_poly(outer, z_thick=6.2, bevel=1.5, bot_bevel=0.45, name="s0a_wg_sh")

    fin_L = [(-12.0, 78.0), (-16.0, 18.0), (-15.0, -22.0), (-9.0, -78.0)]
    fin_R = [(-4.0, 78.0), (-6.0, 18.0), (-5.0, -22.0), (-1.0, -78.0)]
    fin = clip_flat_back_mm(_make_curved_ribbon_pair(fin_L, fin_R, z_foot=5.4, z_peak=13.2, sharpness=0.80, n_s=36, n_u=16, z_base=2.0, name="s0a_wg_fin"))
    wsp_L = [(2.0, 26.0), (40.0, 42.0), (78.0, 54.0)]
    wsp_R = [(2.0, 18.0), (38.0, 34.0), (72.0, 46.0)]
    wing_sp = clip_flat_back_mm(_make_curved_ribbon_pair(wsp_L, wsp_R, z_foot=5.2, z_peak=10.8, sharpness=0.74, n_s=28, n_u=14, z_base=2.0, name="s0a_wg_wsp"))

    # HUGE pierced wing aperture + 2 angled cooling gill slots!
    gills = union_all([
        _beveled_slot_cutter(28.0, 10.5, 12.0, bevel=0.80, cx=0.0, cy=0.0, z0=-1.0).rotate([0.0, 0.0, 16.0]).translate([32.0, 49.0, 0.0]),
        _beveled_slot_cutter(22.0, 9.0, 12.0, bevel=0.70, cx=0.0, cy=0.0, z0=-1.0).rotate([0.0, 0.0, -24.0]).translate([26.0, -15.0, 0.0]),
        _beveled_slot_cutter(6.0, 18.0, 12.0, bevel=0.65, cx=-24.0, cy=8.0, z0=-1.0),
    ])
    rivs = union_all([
        _make_slotted_screw_head(-22.0, sy, 2.6, 4.4, 9.2, 30.0, 24)
        for sy in (44.0, -44.0)
    ])

    flat = clip_flat_back_mm((shell - gills) + fin + wing_sp + rivs)
    brs = [
        _make_clean_underside_bridge(-10.0, 50.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(-10.0, -50.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=72.0, r_vert=205.0, bridges=None, max_edge_mm=2.6)


def c030_p01_silversquad_zero_collar_pin() -> mf.Manifold:
    """Soldier 0 - Anby's Triangular '0' Silver Squad Collar Rank Pin (34 x 32 mm, rear magnet pocket)."""
    tri = _ensure_ccw(np.array([[-17.0, 14.0], [17.0, 14.0], [0.0, -18.0]], dtype=np.float64))
    base = _beveled_poly(tri, z_thick=5.4, bevel=1.0, bot_bevel=0.35, name="s0a_p1_b")
    zero = _make_extruded_text("0", font_size=14.0, height=2.2, max_w=12.0, max_h=14.0).translate([0.0, 2.5, 4.8])
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + zero), "magnet", 34.0, 32.0, z_floor_avail=5.0, cy_hint=3.0)
    return _ground_manifold(body)


def c030_p02_lightning_wing_hair_clip() -> mf.Manifold:
    """Soldier 0 - Anby's Swept Lightning-Wing Hair Clip (52 x 22 mm, MW_66 hair-clip rear tunnel)."""
    poly = _ensure_ccw(np.array([[-26.0, -4.0], [-4.0, 11.0], [26.0, 7.0], [14.0, -2.0], [22.0, -10.0], [-14.0, -11.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.8, bevel=1.1, bot_bevel=0.35, name="s0a_p2_b")
    rib = _chamfered_box(34.0, 3.6, 2.4, bevel=0.45, cx=0.0, cy=0.0, z0=5.0).rotate([0.0, 0.0, 12.0])
    body = _make_hairclip_mount(clip_flat_back_mm(base + rib), cx=-2.0, cy=0.0, z_thick=5.8, tunnel_w=8.8)
    return _ground_manifold(body)


def c030_p03_speedharness_cord_toggle() -> mf.Manifold:
    """Soldier 0 - Anby's Geometric Harness Cord Lock Stud (26 x 20 mm, rear stitch tunnel)."""
    base = _beveled_poly(_poly_regular(6, 13.0, 10.0, 0.0), z_thick=5.4, bevel=1.0, bot_bevel=0.35, name="s0a_p3_b")
    dome = make_domed_bead_mm(0.0, 0.0, 6.4, 5.2, z_base=3.8, z_foot=5.4, z_peak=8.6, n_ang=24, n_rad=8)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + dome), "stitch", 26.0, 20.0, z_floor_avail=5.0)
    return _ground_manifold(body)


def c030_p04_silversquad_boot_ankle_clasp() -> mf.Manifold:
    """Soldier 0 - Anby's Angular Speed-Boot Ankle Strap Clasp (46 x 26 mm, pierced)."""
    outer = _ensure_ccw(np.array([[-23.0, -8.0], [-14.0, -13.0], [14.0, -13.0], [23.0, -8.0], [23.0, 8.0], [14.0, 13.0], [-14.0, 13.0], [-23.0, 8.0]], dtype=np.float64))
    base = _beveled_poly(outer, z_thick=6.8, bevel=1.15, bot_bevel=0.35, name="s0a_p4_b")
    s1 = _beveled_slot_cutter(6.5, 16.0, 12.0, bevel=0.75, cx=-13.5, cy=0.0, z0=-2.0)
    s2 = _beveled_slot_cutter(6.5, 16.0, 12.0, bevel=0.75, cx=13.5, cy=0.0, z0=-2.0)
    bar = _chamfered_box(12.0, 4.2, 2.6, bevel=0.45, cx=0.0, cy=0.0, z0=6.0)
    return _ground_manifold(clip_flat_back_mm((base - s1 - s2) + bar))


# ===========================================================================
# C031 — YIXUAN (Yunkui Summit — Grandmaster)
# ===========================================================================
def c031_h01_octagonal_bagua_taoist_hairpin_crest() -> mf.Manifold:
    """Yixuan's Octagonal Bagua / Yin-Yang Taoist Hairpin Crest (70 x 146 mm tall hairpin, flat Z=0)."""
    # Upper octagonal Bagua crest (centered at Y = +36 mm, R = 35 mm) flowing into a sculpted taoist hairpin shaft (to Y = -74 mm)!
    cy_bag = 36.0
    oct_out = _subdivide_polygon(_poly_regular(8, 35.0, 35.0, phase_deg=22.5, cx=0.0, cy=cy_bag), max_edge=2.4)
    bag_base = _beveled_poly(oct_out, z_thick=6.4, bevel=1.35, bot_bevel=0.40, name="yix_bag_b")
    bag_rim = _make_fluted_border_ring(oct_out, ring_w=4.4, z_foot=3.8, z_rim_in=9.8, z_rim_out=10.0, z_floor=8.0, n_u=20, max_edge=2.4, name="yix_bag_r")

    # All 8 authentic Bagua trigram bar triads arrayed radially around the octagonal bezel!
    trigram_patterns = [
        (1, 1, 1), (0, 1, 1), (1, 0, 1), (0, 0, 1),
        (1, 1, 0), (0, 1, 0), (1, 0, 0), (0, 0, 0),
    ]
    trigrams = []
    for k, pat in enumerate(trigram_patterns):
        ang = k * 45.0
        for row_i, solid_bar in enumerate(pat):
            ry = 20.0 + row_i * 3.4
            if solid_bar:
                b = _chamfered_box(10.5, 1.8, 2.2, bevel=0.28, cx=0.0, cy=ry, z0=6.0)
            else:
                b = _chamfered_box(4.2, 1.8, 2.2, bevel=0.28, cx=-3.2, cy=ry, z0=6.0) + _chamfered_box(4.2, 1.8, 2.2, bevel=0.28, cx=3.2, cy=ry, z0=6.0)
            trigrams.append(b.rotate([0.0, 0.0, ang]).translate([0.0, cy_bag, 0.0]))

    # Central sculpted Yin-Yang Taiji S-curve medallion + twin opposing domes!
    taiji_ring = _make_fluted_border_ring(_poly_circle(0.0, cy_bag, 15.8, 15.8, n=44), ring_w=3.0, z_foot=4.5, z_rim_in=9.8, z_rim_out=10.0, z_floor=8.2, n_u=18, max_edge=2.0, name="yix_taiji_r")
    s_curve_L = [(0.0, cy_bag + 12.5), (-5.5, cy_bag + 6.5), (0.0, cy_bag), (5.5, cy_bag - 6.5), (0.0, cy_bag - 12.5)]
    s_curve_R = [(2.2, cy_bag + 12.0), (-3.0, cy_bag + 6.0), (2.2, cy_bag), (7.8, cy_bag - 6.5), (2.2, cy_bag - 12.0)]
    taiji_s = clip_flat_back_mm(_make_curved_ribbon_pair(s_curve_L, s_curve_R, z_foot=5.4, z_peak=9.8, sharpness=0.68, n_s=36, n_u=12, z_base=2.0, name="yix_s_rib"))
    yin_dot = make_domed_bead_mm(0.0, cy_bag + 6.2, 3.2, 3.2, z_base=5.4, z_foot=7.8, z_peak=10.2, n_ang=20, n_rad=7)
    yang_dot = make_domed_bead_mm(0.0, cy_bag - 6.2, 3.2, 3.2, z_base=5.4, z_foot=7.8, z_peak=10.2, n_ang=20, n_rad=7)

    # Flowing sculpted cloud-guard crossbar + tapered double-fluted taoist hairpin prong shaft down to Y = -74 mm!
    guard_r = _beveled_poly(_ensure_ccw(np.array([[4.0, 2.0], [26.0, 4.0], [30.0, -4.0], [18.0, -10.0], [4.0, -8.0]], dtype=np.float64)), z_thick=6.2, bevel=1.2, bot_bevel=0.35, name="yix_grd_r")
    prong = _beveled_poly(_ensure_ccw(np.array([[-7.5, 4.0], [7.5, 4.0], [5.4, -44.0], [2.4, -74.0], [-2.4, -74.0], [-5.4, -44.0]], dtype=np.float64)), z_thick=6.2, bevel=1.35, bot_bevel=0.45, name="yix_prong")
    prong_keel_L = [(0.0, 0.0), (-2.6, -34.0), (0.0, -68.0)]
    prong_keel = clip_flat_back_mm(_make_curved_ribbon_pair(prong_keel_L, [(-x, y) for x, y in prong_keel_L], z_foot=5.0, z_peak=8.6, sharpness=0.72, n_s=28, n_u=12, z_base=2.0, name="yix_p_keel"))

    body = clip_flat_back_mm(bag_base + bag_rim + union_all(trigrams) + taiji_ring + taiji_s + yin_dot + yang_dot + mirror_x_union(guard_r) + prong + prong_keel)
    body = _make_hairclip_mount(body, cx=0.0, cy=cy_bag, z_thick=6.4, tunnel_w=9.8)
    return _ground_manifold(body)


def c031_h02_gilded_inkcloud_jade_collar_lock() -> mf.Manifold:
    """Yixuan's Traditional Open-Arch Ruyi Ink-Cloud Jade Collar Lock (158 x 84 mm Chinese Xiangquan horseshoe arch, flat Z=0)."""
    # Traditional Chinese Xiangquan high-swept U-arch collar lock with DEEP OPEN upper neck arch + hanging Ruyi jade pendant!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-79.0, 38.0], [-60.0, 44.0], [-52.0, 24.0], [-36.0, 4.0], [-18.0, -2.0],
        [18.0, -2.0], [36.0, 4.0], [52.0, 24.0], [60.0, 44.0], [79.0, 38.0],
        [72.0, 6.0], [50.0, -16.0], [22.0, -26.0], [0.0, -38.0],
        [-22.0, -26.0], [-50.0, -16.0], [-72.0, 6.0],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(outer, z_thick=6.4, bevel=1.45, bot_bevel=0.40, name="yix_col_pl")

    # Twin sweeping C^2 gilded cloud ribbons curving up the horseshoe collar horns + pierced cloud vents!
    cl_L = [(14.0, -10.0), (42.0, -6.0), (62.0, 12.0), (68.0, 34.0)]
    cl_R = [(14.0, -18.0), (44.0, -14.0), (68.0, 6.0), (75.0, 30.0)]
    cloud_r = clip_flat_back_mm(_make_curved_ribbon_pair(cl_L, cl_R, z_foot=5.0, z_peak=10.6, sharpness=0.66, n_s=36, n_u=14, z_base=1.8, name="yix_cl_r"))
    vol_r = make_domed_bead_mm(66.0, 34.0, 6.4, 6.4, z_base=4.5, z_foot=7.8, z_peak=11.0, n_ang=24, n_rad=8)
    slot_r = (
        _beveled_slot_cutter(15.0, 5.2, 12.0, bevel=0.7, cx=0.0, cy=0.0, z0=-1.0)
        .rotate([0.0, 0.0, 54.0])
        .translate([53.0, 13.0, 0.0])
    )

    # Central stepped octagonal jade tablet + faceted emerald/jade cabochon + 3 bottom hanging tassel eyelets!
    jade_frame = _make_fluted_border_ring(_poly_regular(8, 19.0, 20.0, 22.5, cx=0.0, cy=-15.0), ring_w=3.8, z_foot=4.8, z_rim_in=11.0, z_rim_out=11.2, z_floor=9.2, n_u=20, max_edge=2.2, name="yix_j_fr")
    jade_gem = make_faceted_diamond_gem_mm(0.0, -15.0, 11.2, 12.6, z_base=6.0, z_girdle=9.8, z_apex=13.2)
    eyelets = union_all([
        make_jump_ring_eyelet(ex, ey, outer_r=4.8, hole_r=2.2, z_base=-0.3, z_top=5.6)
        for (ex, ey) in [(-46.0, -18.5), (0.0, -40.5), (46.0, -18.5)]
    ])

    body = clip_flat_back_mm((plate - mirror_x_union(slot_r)) + mirror_x_union(cloud_r + vol_r) + jade_frame + jade_gem + eyelets)
    body = _apply_safe_rear_mount(body, "magnet", 158.0, 84.0, z_floor_avail=5.8, cy_hint=-15.0)
    return _ground_manifold(body)


def c031_h03_grandmaster_octagonal_obi_medallion() -> mf.Manifold:
    """Yixuan's Grandmaster Pierced Lantern-Screen Octagonal Obi Medallion (108 x 142 mm + twin tassel pendants, flat Z=0)."""
    # Ornate airy pierced openwork octagonal waist medallion (at Y=+12) with 8 HUGE lattice windows + twin hanging jade tassel pendants!
    cy_m = 12.0
    oct_out = _subdivide_polygon(_poly_regular(8, 54.0, 54.0, phase_deg=22.5, cx=0.0, cy=cy_m), max_edge=2.6)
    base = _beveled_poly(oct_out, z_thick=7.0, bevel=1.5, bot_bevel=0.45, name="yix_obi_b")
    rim = _make_fluted_border_ring(oct_out, ring_w=5.6, z_foot=4.2, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.8, n_u=20, max_edge=2.6, name="yix_obi_r")

    # 8 LARGE pierced radial lattice windows (massive airy openwork -> totally distinct from solid medallions!)
    cutouts = union_all([
        _beveled_slot_cutter(15.5, 13.0, 14.0, bevel=0.85, cx=33.5, cy=0.0, z0=-1.0).rotate([0.0, 0.0, k * 45.0 + 22.5]).translate([0.0, cy_m, 0.0])
        for k in range(8)
    ])
    card_boss = union_all([
        make_domed_bead_mm(35.0 * math.cos(math.radians(a)), cy_m + 35.0 * math.sin(math.radians(a)), 5.0, 5.0, z_base=4.8, z_foot=8.2, z_peak=11.4, n_ang=22, n_rad=8)
        for a in (0.0, 90.0, 180.0, 270.0)
    ])
    inner_ring = _make_fluted_border_ring(_poly_circle(0.0, cy_m, 21.5, 21.5, n=48), ring_w=4.4, z_foot=5.0, z_rim_in=11.8, z_rim_out=12.0, z_floor=9.8, n_u=20, max_edge=2.2, name="yix_obi_in")
    star_core = make_radial_star_mm(0.0, cy_m, 8, 16.5, 12.2, 6.8, z_base=5.5, z_skirt=7.2, z_valley=8.4, z_apex=12.4)
    center_gem = make_faceted_diamond_gem_mm(0.0, cy_m, 8.8, 8.8, z_base=7.2, z_girdle=11.0, z_apex=14.4)

    # Twin prominent sculpted hanging jade tassel pendant drops descending cleanly down to Y = -72 mm!
    pend_r = _beveled_poly(_ensure_ccw(np.array([[18.0, -34.0], [28.0, -34.0], [32.0, -56.0], [23.0, -72.0], [14.0, -56.0]], dtype=np.float64)), z_thick=6.2, bevel=1.25, bot_bevel=0.40, name="yix_pnd_r")
    pend_gem_r = make_faceted_diamond_gem_mm(23.0, -54.0, 5.2, 8.4, z_base=4.6, z_girdle=7.8, z_apex=10.6)
    top_bail = make_jump_ring_eyelet(0.0, cy_m + 54.5, outer_r=6.2, hole_r=2.8, z_base=-0.3, z_top=6.4)

    body = clip_flat_back_mm((base + rim - cutouts) + card_boss + inner_ring + star_core + center_gem + mirror_x_union(pend_r + pend_gem_r) + top_bail)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 108.0, 142.0, z_floor_avail=6.4, cy_hint=cy_m)
    return _ground_manifold(body)


def c031_h04_curved_cloudscroll_sleeve_cuff() -> mf.Manifold:
    """Yixuan's Pierced Tall Lotus-Crested Ruyi-Cloud Sleeve Cuff (128 x 82 mm tall lotus-diamond open filigree arc)."""
    # Dramatic tall pointed lotus-diamond central crest (+46/-36) flaring into slender wide pierced cloud-scroll wings!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-64.0, 16.0], [-36.0, 19.0], [-18.0, 22.0], [0.0, 46.0], [18.0, 22.0], [36.0, 19.0], [64.0, 16.0],
        [64.0, -16.0], [36.0, -19.0], [16.0, -22.0], [0.0, -36.0], [-16.0, -22.0], [-36.0, -19.0], [-64.0, -16.0],
    ], dtype=np.float64)), max_edge=2.6)
    shell = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.40, name="yix_cuff_sh")

    # 4 large pierced cloud-scroll openings along both cuff wings!
    wins_r = union_all([
        _beveled_slot_cutter(16.0, 14.0, 12.0, bevel=0.8, cx=wx, cy=0.0, z0=-1.0)
        for wx in (27.0, 48.0)
    ])
    sc_L = [(-56.0, 12.0), (-26.0, 15.0), (0.0, 38.0), (26.0, 15.0), (56.0, 12.0)]
    sc_R = [(-56.0, 7.0), (-26.0, 10.0), (0.0, 30.0), (26.0, 10.0), (56.0, 7.0)]
    scroll = clip_flat_back_mm(_make_curved_ribbon_pair(sc_L, sc_R, z_foot=4.8, z_peak=9.8, sharpness=0.68, n_s=44, n_u=14, z_base=2.0, name="yix_cuff_sc"))
    gem = make_faceted_diamond_gem_mm(0.0, 4.0, 11.4, 18.0, z_base=5.0, z_girdle=8.8, z_apex=12.8)
    pearls = union_all([
        make_domed_bead_mm(px, 0.0, 3.6, 3.6, z_base=4.6, z_foot=7.4, z_peak=10.2, n_ang=20, n_rad=7)
        for px in (-37.5, -16.5, 16.5, 37.5)
    ])

    flat = clip_flat_back_mm((shell - mirror_x_union(wins_r)) + scroll + gem + pearls)
    brs = [
        _make_clean_underside_bridge(-57.0, 0.0, tun_w=10.5, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(57.0, 0.0, tun_w=10.5, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=160.0, bridges=None, max_edge_mm=2.3)


def c031_p01_yunkui_tassel_bell_cap() -> mf.Manifold:
    """Yixuan's Fluted Gilded Tassel Cord Cap (24 x 34 mm, top jump-ring eyelet)."""
    poly = _ensure_ccw(np.array([[-11.0, -13.0], [11.0, -13.0], [8.5, 6.0], [4.5, 12.0], [-4.5, 12.0], [-8.5, 6.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=6.2, bevel=1.3, bot_bevel=0.40, name="yix_p1_b")
    ribs = union_all([_chamfered_box(2.0, 18.0, 2.2, bevel=0.35, cx=rx, cy=-2.0, z0=5.4) for rx in (-5.0, 0.0, 5.0)])
    eye = make_jump_ring_eyelet(0.0, 15.0, outer_r=4.6, hole_r=2.1, z_base=-0.3, z_top=5.6)
    return _ground_manifold(clip_flat_back_mm(base + ribs + eye))


def c031_p02_bagua_trigram_coat_button() -> mf.Manifold:
    """Yixuan's Octagonal Taoist Coat Toggle Stud (26 mm across, rear stitch tunnel)."""
    base = _beveled_poly(_poly_regular(8, 13.0, 13.0, 22.5), z_thick=5.4, bevel=1.0, bot_bevel=0.35, name="yix_p2_b")
    dome = make_domed_bead_mm(0.0, 0.0, 7.2, 7.2, z_base=3.8, z_foot=5.4, z_peak=8.2, n_ang=24, n_rad=7)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + dome), "stitch", 26.0, 26.0, z_floor_avail=5.0)
    return _ground_manifold(body)


def c031_p03_inkcloud_ribbon_end_finial() -> mf.Manifold:
    """Yixuan's Curved Ruyi-Cloud Ribbon Weight Drop (28 x 44 mm, top jump-ring eyelet)."""
    poly = _ensure_ccw(np.array([[0.0, 16.0], [10.0, 8.0], [14.0, -4.0], [8.0, -16.0], [0.0, -22.0], [-8.0, -16.0], [-14.0, -4.0], [-10.0, 8.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.8, bevel=1.2, bot_bevel=0.35, name="yix_p3_b")
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 6.2, 8.4, z_base=4.2, z_girdle=7.0, z_apex=9.6)
    eye = make_jump_ring_eyelet(0.0, 19.5, outer_r=4.6, hole_r=2.1, z_base=-0.3, z_top=5.4)
    return _ground_manifold(clip_flat_back_mm(base + gem + eye))


def c031_p04_taoist_sash_slide_keeper() -> mf.Manifold:
    """Yixuan's Beveled Gold Obi Cord Slide Clasp (42 x 24 mm, pierced)."""
    base = _beveled_poly(_poly_rounded_rect(42.0, 24.0, 4.5, n_arc=5), z_thick=6.4, bevel=1.1, bot_bevel=0.35, name="yix_p4_b")
    s1 = _beveled_slot_cutter(7.0, 14.0, 12.0, bevel=0.75, cx=-11.5, cy=0.0, z0=-2.0)
    s2 = _beveled_slot_cutter(7.0, 14.0, 12.0, bevel=0.75, cx=11.5, cy=0.0, z0=-2.0)
    bead = make_domed_bead_mm(0.0, 0.0, 4.2, 6.2, z_base=4.6, z_foot=6.4, z_peak=8.8, n_ang=20, n_rad=7)
    return _ground_manifold(clip_flat_back_mm((base - s1 - s2) + bead))


# ===========================================================================
# C032 — JU FUFU (Yunkui Summit — Disciple)
# ===========================================================================
def c032_h01_tigerpaw_bell_hairclasp_pair() -> mf.Manifold:
    """Ju Fufu's Wide-Splayed 4-Toe Tiger-Paw Bell Hair-Clasp Pair (84 x 82 mm splayed toes + flanking rings, flat Z=0)."""
    # Sculpted plump geometric tiger-paw palm pad + 4 WIDELY SPLAYED fanned toe-bean pods with clear gaps + flanking rings!
    palm = _beveled_poly(_poly_circle(0.0, -10.0, 23.5, 20.5, n=44), z_thick=6.6, bevel=1.55, bot_bevel=0.45, name="juf_palm")
    palm_rim = _make_fluted_border_ring(_poly_circle(0.0, -10.0, 23.5, 20.5, n=44), ring_w=3.8, z_foot=4.0, z_rim_in=8.8, z_rim_out=9.0, z_floor=7.2, n_u=18, max_edge=2.0, name="juf_palm_r")

    # 4 widely splayed fanned toe pads with crisp daylight gaps between every toe!
    toes = []
    toe_specs = [(-32.0, 10.0, 9.2, 11.4, 38.0), (-12.5, 28.0, 9.6, 12.0, 14.0), (12.5, 28.0, 9.6, 12.0, -14.0), (32.0, 10.0, 9.2, 11.4, -38.0)]
    for tx, ty, trx, try_, rot in toe_specs:
        tp = _poly_circle(0.0, 0.0, trx, try_, n=32)
        t_base = _beveled_poly(tp, z_thick=6.2, bevel=1.35, bot_bevel=0.40, name="juf_toe").rotate([0.0, 0.0, rot]).translate([tx, ty, 0.0])
        t_pad = make_domed_bead_mm(0.0, 0.0, 0.62 * trx, 0.62 * try_, z_base=4.2, z_foot=6.2, z_peak=9.8, n_ang=22, n_rad=8).rotate([0.0, 0.0, rot]).translate([tx, ty, 0.0])
        dx_p, dy_p = 0.0 - tx, -10.0 - ty
        dist_p = math.hypot(dx_p, dy_p)
        ang_p = math.degrees(math.atan2(dy_p, dx_p))
        web = _chamfered_box(dist_p, 7.2, 5.2, bevel=0.8, cx=0.5 * dist_p, cy=0.0, z0=0.0).rotate([0.0, 0.0, ang_p]).translate([tx, ty, 0.0])
        toes.append(t_base + t_pad + web)

    # Prominent spherical Yunkui temple suzu bell + twin flanking lower tassel rings!
    bell = _make_suzu_bell_dome(0.0, -10.0, radius=14.6, z_base=5.4, z_peak=16.8, cross_slit=True, n_seg=44)
    ear_bails = union_all([
        make_jump_ring_eyelet(-18.0, -25.0, outer_r=6.4, hole_r=3.0, z_base=-0.3, z_top=5.8),
        make_jump_ring_eyelet(18.0, -25.0, outer_r=6.4, hole_r=3.0, z_base=-0.3, z_top=5.8),
        make_jump_ring_eyelet(0.0, -32.0, outer_r=5.2, hole_r=2.4, z_base=-0.3, z_top=5.8),
    ])

    body = clip_flat_back_mm(palm + palm_rim + union_all(toes) + bell + ear_bails)
    body = _make_hairclip_mount(body, cx=0.0, cy=-10.0, z_thick=6.4, tunnel_w=9.4)
    return _ground_manifold(body)


def c032_h02_martialarts_braidedknot_lapel_brooch() -> mf.Manifold:
    """Ju Fufu's Martial-Arts Braided Chinese Pan-Chang Knot Lapel Brooch (82 x 106 mm pierced lattice, flat Z=0)."""
    # Authentic Chinese endless braided knot (Pan-Chang) with 4 protruding corner ear loops + bottom tassel bail!
    # Built from genuine interlaced beveled diamond grid bars + 4 pierced rounded corner knot loops!
    bars = []
    for off in (-18.0, -6.0, 6.0, 18.0):
        bars.append(_chamfered_box(58.0, 5.6, 7.6, bevel=1.35, cx=0.0, cy=off, z0=0.0).rotate([0.0, 0.0, 45.0]))
        bars.append(_chamfered_box(58.0, 5.6, 7.6, bevel=1.35, cx=0.0, cy=off, z0=0.0).rotate([0.0, 0.0, -45.0]))
    knot_core = union_all(bars)

    # 8 classic Chinese knot outer petal loops (4 cardinal big loops + 4 diagonal accent ears!)
    loops = []
    for (lx, ly, r_in, r_out) in [
        (0.0, 38.0, 6.2, 11.4), (0.0, -38.0, 6.2, 11.4),
        (-34.0, 0.0, 5.4, 10.2), (34.0, 0.0, 5.4, 10.2),
        (-25.0, 25.0, 4.4, 8.6), (25.0, 25.0, 4.4, 8.6),
        (-25.0, -25.0, 4.4, 8.6), (25.0, -25.0, 4.4, 8.6),
    ]:
        loops.append(_make_pierced_ring_toroid(lx, ly, r_in=r_in, r_out=r_out, z_base=0.0, z_top=7.4, n_seg=32))

    # Central solid backing diamond for rear brooch/magnet + sculpted jade bead medallion!
    back_pad = _beveled_poly(_poly_regular(4, 24.0, 24.0, 0.0), z_thick=6.2, bevel=1.2, bot_bevel=0.40, name="juf_kn_pad")
    med_ring = _make_fluted_border_ring(_poly_circle(0.0, 0.0, 14.5, 14.5, n=40), ring_w=3.6, z_foot=5.0, z_rim_in=10.8, z_rim_out=11.0, z_floor=9.0, n_u=18, max_edge=2.0, name="juf_kn_ring")
    jade_bead = make_domed_bead_mm(0.0, 0.0, 9.6, 9.6, z_base=6.0, z_foot=8.8, z_peak=13.2, n_ang=28, n_rad=9)
    # Bottom hanging silk-tassel bell-cap loop extending to Y = -54 mm
    tassel_eye = make_jump_ring_eyelet(0.0, -50.5, outer_r=5.2, hole_r=2.4, z_base=-0.3, z_top=6.2)

    body = clip_flat_back_mm(knot_core + union_all(loops) + back_pad + med_ring + jade_bead + tassel_eye)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 82.0, 106.0, z_floor_avail=5.8, cy_hint=0.0)
    return _ground_manifold(body)


def c032_h03_fiery_huwei_cauldron_belt_buckle() -> mf.Manifold:
    """Ju Fufu's Fiery Hu-Wei Tripod Ding Cauldron Belt Buckle (132 x 116 mm splayed tripod + soaring flame crown, flat Z=0)."""
    # Iconic Hu-Wei tripod bronze cauldron belly + 3 tall widely splayed bronze legs + oversized pierced ring ears + soaring flame crown!
    belly_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-42.0, 8.0], [42.0, 8.0], [45.0, -6.2], [35.6, -24.0], [18.0, -30.0],
        [-18.0, -30.0], [-35.6, -24.0], [-45.0, -6.2],
    ], dtype=np.float64)), max_edge=2.4)
    belly = _beveled_poly(belly_poly, z_thick=8.6, bevel=1.8, bot_bevel=0.45, name="juf_ding_b")
    belly_rim = _make_fluted_border_ring(belly_poly, ring_w=4.6, z_foot=5.0, z_rim_in=11.0, z_rim_out=11.2, z_floor=9.2, n_u=20, max_edge=2.4, name="juf_ding_r")

    # 3 TALL widely splayed sturdy tripod cauldron legs projecting down to Y = -58 mm with wide daylight gaps!
    leg_c = _beveled_poly(_ensure_ccw(np.array([[-6.5, -24.0], [6.5, -24.0], [4.5, -56.0], [-4.5, -56.0]], dtype=np.float64)), z_thick=7.6, bevel=1.35, bot_bevel=0.40, name="juf_leg_c")
    leg_r = _beveled_poly(_ensure_ccw(np.array([[22.0, -22.0], [34.0, -20.0], [44.0, -56.0], [33.0, -58.0]], dtype=np.float64)), z_thick=7.6, bevel=1.35, bot_bevel=0.40, name="juf_leg_r")

    # Twin oversized upturned Ding cauldron bronze ring handles projecting cleanly to X = ±66 mm!
    ear_r = _make_pierced_ring_toroid(49.5, 12.0, r_in=10.5, r_out=16.8, z_base=0.0, z_top=8.6, n_seg=40)

    # Tall soaring 3-spire Hu-Wei flame crown blazing up to Y = +58 mm with dramatic open notches between flame tongues!
    flame_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-30.0, 2.0], [-34.0, 34.0], [-18.0, 18.0], [0.0, 58.0], [18.0, 18.0], [34.0, 34.0], [30.0, 2.0],
    ], dtype=np.float64)), max_edge=2.4)
    flames = _beveled_poly(flame_poly, z_thick=7.2, bevel=1.45, bot_bevel=0.40, name="juf_flames")
    fl_keel_L = [(0.0, 52.0), (-4.5, 28.0), (0.0, 6.0)]
    fl_keel = clip_flat_back_mm(_make_curved_ribbon_pair(fl_keel_L, [(-x, y) for x, y in fl_keel_L], z_foot=5.8, z_peak=10.8, sharpness=0.72, n_s=24, n_u=12, z_base=2.0, name="juf_fl_k"))
    fl_side_L = [(28.0, 28.0), (20.0, 16.0), (18.0, 6.0)]
    fl_side_R = [(31.5, 25.0), (25.0, 14.0), (23.5, 6.0)]
    fl_side = mirror_x_union(clip_flat_back_mm(_make_curved_ribbon_pair(fl_side_L, fl_side_R, z_foot=5.6, z_peak=9.8, sharpness=0.70, n_s=22, n_u=12, z_base=2.0, name="juf_fl_s")))
    face_eyes = mirror_x_union(make_domed_bead_mm(17.0, -7.0, 5.4, 4.2, z_base=6.0, z_foot=9.2, z_peak=12.2, n_ang=22, n_rad=7))
    ember = make_faceted_diamond_gem_mm(0.0, -12.0, 9.0, 10.6, z_base=6.5, z_girdle=10.4, z_apex=13.8)
    lip_bar = _chamfered_box(84.0, 6.2, 4.4, bevel=0.9, cx=0.0, cy=8.0, z0=7.0)

    body = clip_flat_back_mm(belly + belly_rim + leg_c + mirror_x_union(leg_r + ear_r) + flames + fl_keel + fl_side + face_eyes + ember + lip_bar)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 132.0, 116.0, z_floor_avail=7.0, cy_hint=-8.0)
    return _ground_manifold(body)


def c032_h04_curved_scalloped_martial_wristband() -> mf.Manifold:
    """Ju Fufu's Slender Pierced-Ring Martial-Arts Bell Wrist Band (118 x 38 mm slim bell-ring band arc)."""
    # Ultra-slender scalloped martial-arts wrist band with twin LARGE pierced flanking rings & protruding central bell pod!
    bar = _beveled_poly(_poly_rounded_rect(76.0, 22.0, 7.0, n_arc=6), z_thick=5.8, bevel=1.35, bot_bevel=0.40, name="juf_wb_bar")
    # Protruding central round tiger-bell pod (r = 18.5 mm -> creates distinctive bulging-center silhouette!)
    pod = _beveled_poly(_poly_circle(0.0, 0.0, 19.0, 19.0, n=40), z_thick=6.2, bevel=1.45, bot_bevel=0.40, name="juf_wb_pod")
    bell = _make_suzu_bell_dome(0.0, 0.0, radius=13.5, z_base=4.8, z_peak=15.0, cross_slit=True, n_seg=40)
    # Twin LARGE pierced flanking martial-arts cord-rings at X = ±45 mm!
    ring_r = _make_pierced_ring_toroid(45.0, 0.0, r_in=8.5, r_out=14.8, z_base=0.0, z_top=6.6, n_seg=36)
    beads = mirror_x_union(
        make_domed_bead_mm(25.0, 0.0, 3.8, 3.8, z_base=4.4, z_foot=7.0, z_peak=9.8, n_ang=20, n_rad=7)
        + make_domed_bead_mm(25.0, 9.0, 2.4, 2.4, z_base=4.4, z_foot=6.8, z_peak=8.8, n_ang=18, n_rad=6)
        + make_domed_bead_mm(25.0, -9.0, 2.4, 2.4, z_base=4.4, z_foot=6.8, z_peak=8.8, n_ang=18, n_rad=6)
    )

    flat = clip_flat_back_mm(bar + pod + bell + mirror_x_union(ring_r) + beads)
    brs = [
        _make_clean_underside_bridge(-24.0, 0.0, tun_w=10.5, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(24.0, 0.0, tun_w=10.5, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=44.0, r_vert=155.0, bridges=None, max_edge_mm=2.2)


def c032_p01_mandarin_frog_clasp_toggle() -> mf.Manifold:
    """Ju Fufu's Sculpted Chinese Mandarin Frog-Button Jacket Clasp (46 x 20 mm, rear stitch tunnel)."""
    bar = _beveled_poly(_poly_rounded_rect(36.0, 9.0, 4.0, n_arc=5), z_thick=5.4, bevel=1.1, bot_bevel=0.35, name="juf_p1_bar")
    l_loop = _make_pierced_ring_toroid(-17.0, 0.0, 3.2, 7.0, 0.0, 5.6, 28)
    r_loop = _make_pierced_ring_toroid(17.0, 0.0, 3.2, 7.0, 0.0, 5.6, 28)
    knot = make_domed_bead_mm(0.0, 0.0, 5.8, 5.8, z_base=3.2, z_foot=5.4, z_peak=8.8, n_ang=22, n_rad=7)
    body = _apply_safe_rear_mount(clip_flat_back_mm(bar + l_loop + r_loop + knot), "stitch", 46.0, 20.0, z_floor_avail=5.0)
    return _ground_manifold(body)


def c032_p02_mini_temple_bell_charm() -> mf.Manifold:
    """Ju Fufu's Mini Temple Bell Tassel Charm (22 x 30 mm, top jump-ring eyelet)."""
    bell = _make_suzu_bell_dome(0.0, -2.0, radius=10.5, z_base=0.0, z_peak=9.4, cross_slit=True, n_seg=32)
    eye = make_jump_ring_eyelet(0.0, 11.2, outer_r=4.6, hole_r=2.1, z_base=-0.3, z_top=5.4)
    return _ground_manifold(clip_flat_back_mm(bell + eye))


def c032_p03_flame_scroll_hair_pin() -> mf.Manifold:
    """Ju Fufu's Swept Flame-Tip Hair Ornament (48 x 24 mm, MW_66 hair-clip rear tunnel)."""
    poly = _ensure_ccw(np.array([[-24.0, -4.0], [-10.0, 10.0], [2.0, 4.0], [18.0, 12.0], [24.0, -2.0], [6.0, -11.0], [-14.0, -10.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.8, bevel=1.15, bot_bevel=0.35, name="juf_p3_b")
    bead = make_domed_bead_mm(-6.0, 0.0, 4.8, 4.8, z_base=4.0, z_foot=5.8, z_peak=8.8, n_ang=20, n_rad=7)
    body = _make_hairclip_mount(clip_flat_back_mm(base + bead), cx=-2.0, cy=-1.0, z_thick=5.8, tunnel_w=8.4)
    return _ground_manifold(body)


def c032_p04_disciple_sash_ring_buckle() -> mf.Manifold:
    """Ju Fufu's Pierced Round Martial-Arts Waist Sash Ring Buckle (44 mm dia, pierced)."""
    ring = _make_pierced_ring_toroid(0.0, 0.0, r_in=13.5, r_out=22.0, z_base=0.0, z_top=7.2, n_seg=44)
    beads = union_all([
        make_domed_bead_mm(17.8 * math.cos(math.radians(a)), 17.8 * math.sin(math.radians(a)), 2.8, 2.8, z_base=5.2, z_foot=7.2, z_peak=9.2, n_ang=18, n_rad=6)
        for a in (0.0, 90.0, 180.0, 270.0)
    ])
    return _ground_manifold(clip_flat_back_mm(ring + beads))


# ===========================================================================
# C033 — ALICE THYMEFIELD (Spook Shack — Duelist)
# ===========================================================================
def c033_h01_bunnycrest_diamond_blazer_brooch() -> mf.Manifold:
    """Alice Thymefield's Symmetrical Bunny-Crest Diamond Blazer Brooch (70 x 114 mm tall crowned lozenge, flat Z=0)."""
    # Aristocratic royal lozenge diamond crest topped by twin tall symmetrical stylized heraldic bunny-ear plumes!
    diam_out = _subdivide_polygon(_ensure_ccw(np.array([
        [0.0, 28.0], [26.0, 6.0], [34.0, -10.0], [20.0, -34.0], [0.0, -52.0],
        [-20.0, -34.0], [-34.0, -10.0], [-26.0, 6.0],
    ], dtype=np.float64)), max_edge=2.2)
    base = _beveled_poly(diam_out, z_thick=6.4, bevel=1.4, bot_bevel=0.40, name="ali_br_b")
    rim = _make_fluted_border_ring(diam_out, ring_w=4.4, z_foot=3.8, z_rim_in=9.4, z_rim_out=9.6, z_floor=7.8, n_u=20, max_edge=2.2, name="ali_br_rim")

    # Twin tall symmetrical sculpted heraldic bunny-ear plumes rising cleanly from the diamond crown to Y = +62 mm!
    ear_r_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [4.5, 22.0], [16.5, 20.0], [23.5, 44.0], [18.6, 59.8], [15.4, 61.8], [7.5, 52.0],
    ], dtype=np.float64)), max_edge=2.0)
    ear_r = _beveled_poly(ear_r_poly, z_thick=6.2, bevel=1.35, bot_bevel=0.40, name="ali_ear_r")
    ear_in_pts = _ensure_ccw(np.array([[9.0, 28.0], [14.5, 27.0], [18.5, 43.0], [15.0, 53.0], [10.0, 46.0]], dtype=np.float64))
    ear_in_r = mf.Manifold.extrude(mf.CrossSection([ear_in_pts.tolist()]), 3.0).translate([0.0, 0.0, 4.8])

    # Crossed fencing-rapier filigree X-bars + royal faceted sapphire diamond gem + domed pearls (uniq_n > 1,400!)
    rap_r = (
        _chamfered_box(3.4, 48.0, 3.0, bevel=0.5, cx=0.0, cy=0.0, z0=5.6)
        .rotate([0.0, 0.0, 34.0])
        .translate([0.0, -10.0, 0.0])
    )
    inner_bezel = _make_fluted_border_ring(_poly_circle(0.0, -10.0, 17.5, 22.5, n=44), ring_w=3.8, z_foot=4.8, z_rim_in=11.0, z_rim_out=11.2, z_floor=9.2, n_u=20, max_edge=2.0, name="ali_in_ring")
    gem = make_faceted_diamond_gem_mm(0.0, -10.0, 9.8, 13.8, z_base=6.0, z_girdle=9.8, z_apex=13.6)
    pearls = union_all([
        make_domed_bead_mm(px, py, 3.2, 3.2, z_base=2.5, z_foot=5.8, z_peak=9.8, n_ang=24, n_rad=8)
        for (px, py) in [(-24.0, -8.0), (24.0, -8.0), (0.0, -39.0), (0.0, 18.0), (-14.0, 38.0), (14.0, 38.0)]
    ])

    body = clip_flat_back_mm(base + rim + mirror_x_union(ear_r - ear_in_r) + mirror_x_union(rap_r) + inner_bezel + gem + pearls)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 70.0, 114.0, z_floor_avail=5.8, cy_hint=-10.0)
    return _ground_manifold(body)


def c033_h02_asymmetric_pleatedcape_gilded_clasp() -> mf.Manifold:
    """Alice Thymefield's Asymmetric Pleated-Cape Gilded Clasp (132 x 58 mm rosette + chain-arc + sword-frog, flat Z=0)."""
    # Left: grand aristocratic 12-petal gilded sunburst cape rosette centered at X = -38 mm!
    ros_cx = -38.0
    ros_base = _beveled_poly(_poly_circle(ros_cx, 0.0, 28.0, 28.0, n=48), z_thick=6.8, bevel=1.45, bot_bevel=0.40, name="ali_ros_b")
    ros_rim = _make_fluted_border_ring(_poly_circle(ros_cx, 0.0, 28.0, 28.0, n=48), ring_w=4.6, z_foot=4.2, z_rim_in=10.2, z_rim_out=10.4, z_floor=8.4, n_u=20, max_edge=2.0, name="ali_ros_r")
    ros_star = make_radial_star_mm(ros_cx, 0.0, 10, 21.0, 15.5, 8.2, z_base=5.0, z_skirt=6.8, z_valley=8.0, z_apex=11.4)
    ros_gem = make_faceted_diamond_gem_mm(ros_cx, 0.0, 8.8, 8.8, z_base=6.8, z_girdle=10.4, z_apex=13.6)

    # Right: sleek tapered duelist rapier-hilt frog clasp centered at X = +46 mm (asymmetrical!)
    frog_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [24.0, 14.0], [44.0, 18.0], [66.0, 0.0], [44.0, -18.0], [24.0, -14.0], [18.0, 0.0],
    ], dtype=np.float64)), max_edge=2.0)
    frog_base = _beveled_poly(frog_poly, z_thick=6.4, bevel=1.35, bot_bevel=0.40, name="ali_frog_b")
    frog_gem = make_faceted_diamond_gem_mm(42.0, 0.0, 9.2, 6.4, z_base=4.8, z_girdle=8.4, z_apex=11.2)

    # Twin sweeping C^2 baroque swag-chain ribbons arching asymmetrically between left rosette & right frog clasp!
    top_L = [(-16.0, 12.0), (4.0, 22.0), (28.0, 11.0)]
    top_R = [(-16.0, 4.0), (4.0, 14.0), (28.0, 3.0)]
    bot_L = [(-16.0, -4.0), (4.0, -18.0), (28.0, -3.0)]
    bot_R = [(-16.0, -12.0), (4.0, -26.0), (28.0, -11.0)]
    arc_top = clip_flat_back_mm(_make_curved_ribbon_pair(top_L, top_R, z_foot=4.6, z_peak=9.2, sharpness=0.66, n_s=32, n_u=14, z_base=0.0, name="ali_arc_t"))
    arc_bot = clip_flat_back_mm(_make_curved_ribbon_pair(bot_L, bot_R, z_foot=4.6, z_peak=9.2, sharpness=0.66, n_s=32, n_u=14, z_base=0.0, name="ali_arc_b"))
    chain_beads = union_all([
        make_domed_bead_mm(bx, by, 2.8, 2.8, z_base=5.2, z_foot=8.2, z_peak=10.6, n_ang=18, n_rad=7)
        for (bx, by) in [(-4.0, 16.5), (6.0, 17.5), (16.0, 13.0), (-4.0, -18.5), (6.0, -21.0), (16.0, -14.5)]
    ])

    body = clip_flat_back_mm(ros_base + ros_rim + ros_star + ros_gem + frog_base + frog_gem + arc_top + arc_bot + chain_beads)
    body = apply_magnet_pocket(body, cx=ros_cx, cy=0.0, dia=8.2, depth=2.0)
    body = apply_magnet_pocket(body, cx=42.0, cy=0.0, dia=8.2, depth=2.0)
    return _ground_manifold(body)


def c033_h03_fencingguard_filigree_belt_buckle() -> mf.Manifold:
    """Alice Thymefield's Airy Pierced Rapier S-Guard Filigree Belt Buckle (164 x 86 mm pierced swept quillons, flat Z=0)."""
    # True airy pierced basket-hilt rapier S-guard filigree: central crest flanked by giant OPEN S-scroll guard loops & slim horizontal quillons!
    hub = _beveled_poly(_poly_circle(0.0, 0.0, 25.0, 30.0, n=44), z_thick=7.0, bevel=1.5, bot_bevel=0.40, name="ali_fg_hub")
    med_ring = _make_fluted_border_ring(_poly_circle(0.0, 0.0, 24.5, 29.5, n=44), ring_w=4.4, z_foot=4.8, z_rim_in=11.4, z_rim_out=11.6, z_floor=9.6, n_u=20, max_edge=2.2, name="ali_fg_med")
    gem = make_faceted_diamond_gem_mm(0.0, 0.0, 11.2, 15.2, z_base=6.4, z_girdle=10.4, z_apex=14.2)

    # Twin giant OPEN pierced baroque basket-hilt guard rings flanking at X = ±44 mm + slender sweeping rapier quillon tips to X = ±82 mm!
    guard_ring_r = _make_pierced_ring_toroid(42.0, 0.0, r_in=16.0, r_out=23.5, z_base=0.0, z_top=7.8, n_seg=44)
    quillon_r = _beveled_poly(_ensure_ccw(np.array([
        [18.0, 5.5], [76.0, 12.0], [83.0, 0.0], [76.0, -12.0], [18.0, -5.5],
    ], dtype=np.float64)), z_thick=6.4, bevel=1.35, bot_bevel=0.40, name="ali_fg_ql")
    # Swept upper & lower S-scroll curling guard horns extending cleanly to (±66, ±36)!
    s_top_L = [(14.0, 24.0), (42.0, 38.0), (68.0, 34.0), (62.0, 22.0)]
    s_top_R = [(14.0, 16.0), (42.0, 30.0), (60.0, 26.0), (54.0, 16.0)]
    s_bot_L = [(14.0, -16.0), (42.0, -30.0), (60.0, -26.0), (54.0, -16.0)]
    s_bot_R = [(14.0, -24.0), (42.0, -38.0), (68.0, -34.0), (62.0, -22.0)]
    scrolls_r = (
        clip_flat_back_mm(_make_curved_ribbon_pair(s_top_L, s_top_R, z_foot=4.6, z_peak=9.6, sharpness=0.68, n_s=32, n_u=14, z_base=0.0, name="ali_fg_st"))
        + clip_flat_back_mm(_make_curved_ribbon_pair(s_bot_L, s_bot_R, z_foot=4.6, z_peak=9.6, sharpness=0.68, n_s=32, n_u=14, z_base=0.0, name="ali_fg_sb"))
        + make_domed_bead_mm(64.0, 30.0, 4.2, 4.2, z_base=3.0, z_foot=6.8, z_peak=9.8, n_ang=20, n_rad=7)
        + make_domed_bead_mm(64.0, -30.0, 4.2, 4.2, z_base=3.0, z_foot=6.8, z_peak=9.8, n_ang=20, n_rad=7)
        + make_domed_bead_mm(75.0, 0.0, 4.4, 4.4, z_base=3.0, z_foot=6.6, z_peak=9.8, n_ang=20, n_rad=7)
    )

    body = clip_flat_back_mm(hub + med_ring + gem + mirror_x_union(guard_ring_r + quillon_r + scrolls_r))
    body = _apply_safe_rear_mount(body, "brooch_magnet", 164.0, 86.0, z_floor_avail=6.2, cy_hint=0.0)
    return _ground_manifold(body)


def c033_h04_curved_scalloped_academy_cuff() -> mf.Manifold:
    """Alice Thymefield's Pierced Gothic-Arch Academy Lace Cuff (98 x 86 mm tall pierced lancet-window cuff arc)."""
    # Dramatic flared Gothic-cathedral hourglass cuff with 4 LARGE pierced lancet-arch windows flanking central bunny-diamond!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-49.0, 43.0], [-24.0, 36.0], [0.0, 43.0], [24.0, 36.0], [49.0, 43.0],
        [42.0, 14.0], [38.0, 0.0], [42.0, -14.0], [49.0, -43.0],
        [24.0, -36.0], [0.0, -43.0], [-24.0, -36.0], [-49.0, -43.0],
        [-42.0, -14.0], [-38.0, 0.0], [-42.0, 14.0],
    ], dtype=np.float64)), max_edge=2.8)
    shell = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.40, name="ali_cf_sh")

    # 4 LARGE pierced pointed Gothic lancet arch cutouts (airiest, most aristocratic cuff silhouette!)
    win_r = union_all([
        _beveled_slot_cutter(15.0, 22.0, 12.0, bevel=0.85, cx=24.0, cy=wy, z0=-1.0)
        for wy in (16.5, -16.5)
    ])
    c_ring = _make_fluted_border_ring(_poly_circle(0.0, 0.0, 15.0, 21.0, n=40), ring_w=3.6, z_foot=4.6, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.8, n_u=18, max_edge=2.2, name="ali_cf_cr")
    c_gem = make_faceted_diamond_gem_mm(0.0, 0.0, 7.8, 11.4, z_base=3.8, z_girdle=9.4, z_apex=12.8)
    pearls = union_all([
        make_domed_bead_mm(px, sy * 34.0, 3.0, 3.0, z_base=4.6, z_foot=7.4, z_peak=10.0, n_ang=18, n_rad=7)
        for px in (-41.0, 0.0, 41.0) for sy in (-1.0, 1.0)
    ])

    flat = clip_flat_back_mm((shell - mirror_x_union(win_r)) + c_ring + c_gem + pearls)
    brs = [
        _make_clean_underside_bridge(-36.0, 0.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(36.0, 0.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=42.0, r_vert=155.0, bridges=None, max_edge_mm=2.4)


def c033_p01_academy_crest_blazer_button() -> mf.Manifold:
    """Alice Thymefield's Diamond-Bordered Academy Blazer Button (24 mm dia, rear stitch tunnel)."""
    base = _beveled_poly(_poly_circle(0.0, 0.0, 12.0, 12.0, n=36), z_thick=5.2, bevel=0.95, bot_bevel=0.30, name="ali_p1_b")
    diam = make_faceted_diamond_gem_mm(0.0, 0.0, 6.8, 8.8, z_base=3.8, z_girdle=6.4, z_apex=8.8)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + diam), "stitch", 24.0, 24.0, z_floor_avail=4.8)
    return _ground_manifold(body)


def c033_p02_duelist_collar_sword_tip() -> mf.Manifold:
    """Alice Thymefield's Miniature Fencing-Rapier Collar Tip (42 x 20 mm, rear magnet pocket)."""
    poly = _ensure_ccw(np.array([[-21.0, 8.0], [-8.0, 10.0], [21.0, 0.0], [-8.0, -10.0], [-21.0, -8.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.2, bevel=1.0, bot_bevel=0.35, name="ali_p2_b")
    guard = _chamfered_box(4.2, 16.0, 2.8, bevel=0.5, cx=-10.0, cy=0.0, z0=4.6)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + guard), "magnet", 42.0, 20.0, z_floor_avail=4.8, cy_hint=0.0)
    return _ground_manifold(body)


def c033_p03_pleated_skirt_chain_clip() -> mf.Manifold:
    """Alice Thymefield's Filigree Chain-Anchor Hem Clasp (26 x 34 mm, top eyelet & rear magnet)."""
    poly = _ensure_ccw(np.array([[0.0, 13.0], [13.0, 3.0], [9.0, -13.0], [0.0, -17.0], [-9.0, -13.0], [-13.0, 3.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.6, bevel=1.1, bot_bevel=0.35, name="ali_p3_b")
    eye = make_jump_ring_eyelet(0.0, 16.5, outer_r=4.6, hole_r=2.1, z_base=-0.3, z_top=5.2)
    gem = make_faceted_diamond_gem_mm(0.0, -2.0, 5.8, 7.6, z_base=4.2, z_girdle=7.0, z_apex=9.4)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + eye + gem), "magnet", 26.0, 34.0, z_floor_avail=5.0, cy_hint=-2.0)
    return _ground_manifold(body)


def c033_p04_academy_loafer_buckle() -> mf.Manifold:
    """Alice Thymefield's Gilded Academy Loafer Strap Buckle (38 x 26 mm, pierced)."""
    base = _beveled_poly(_poly_rounded_rect(38.0, 26.0, 5.0, n_arc=6), z_thick=6.2, bevel=1.1, bot_bevel=0.35, name="ali_p4_b")
    hole = _beveled_slot_cutter(24.0, 14.0, 12.0, bevel=0.8, cx=0.0, cy=0.0, z0=-2.0)
    bar = _chamfered_box(4.2, 20.0, 5.2, bevel=0.7, cx=0.0, cy=0.0, z0=0.4)
    return _ground_manifold(clip_flat_back_mm((base - hole) + bar))


# ===========================================================================
# C034 — UKINAMI YUZUHA (Spook Shack)
# ===========================================================================
def c034_h01_tanukibell_ribbon_centerpiece_clasp() -> mf.Manifold:
    """Ukinami Yuzuha's Tanuki-Bell & Checkered Hair-Ribbon Centerpiece Clasp (132 x 74 mm wide bow, flat Z=0)."""
    # Iconic wide pleated Japanese checkered hair-bow with notched swallowtail ribbon loops + twin downward ribbon tails!
    bow_r_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [4.0, 12.0], [34.0, 32.0], [66.0, 36.0], [58.0, 14.0], [64.0, 0.0],
        [52.0, -14.0], [60.0, -34.0], [38.0, -36.0], [24.0, -16.0], [4.0, -12.0],
    ], dtype=np.float64)), max_edge=2.2)
    bow_r = _beveled_poly(bow_r_poly, z_thick=6.8, bevel=1.45, bot_bevel=0.40, name="yuz_bow_r")

    # Crisp recessed Japanese ichimatsu checkerboard paint V-grooves etched across both pleated bow wings!
    chk_r = union_all([
        _chamfered_box(7.2, 7.2, 2.2, bevel=0.35, cx=24.0 + ix * 9.2, cy=-6.0 + iy * 9.2, z0=5.8)
        for ix in range(4) for iy in range(3) if (ix + iy) % 2 == 0
    ])
    # Raised ribbon-pleat fold ribbons radiating across upper & lower bow wings + tail (zero concave ring pinch!)
    pl_L = [(8.0, 9.0), (34.0, 20.0), (58.0, 26.0)]
    pl_R = [(8.0, 2.0), (34.0, 12.0), (56.0, 18.0)]
    pl2_L = [(10.0, -4.0), (32.0, -14.0), (50.0, -28.0)]
    pl2_R = [(10.0, -10.0), (28.0, -20.0), (44.0, -33.0)]
    pleat_r = (
        clip_flat_back_mm(_make_curved_ribbon_pair(pl_L, pl_R, z_foot=5.4, z_peak=10.2, sharpness=0.66, n_s=32, n_u=14, z_base=2.0, name="yuz_pl_r"))
        + clip_flat_back_mm(_make_curved_ribbon_pair(pl2_L, pl2_R, z_foot=5.2, z_peak=9.6, sharpness=0.66, n_s=28, n_u=12, z_base=2.0, name="yuz_pl2_r"))
        + make_domed_bead_mm(50.0, 4.0, 3.4, 3.4, z_base=4.8, z_foot=7.2, z_peak=9.8, n_ang=20, n_rad=7)
    )

    # Central plump knot pad + prominent spherical shrine tanuki suzu bell boss!
    knot = _beveled_poly(_poly_rounded_rect(26.0, 30.0, 6.5, n_arc=6), z_thick=8.0, bevel=1.4, bot_bevel=0.40, name="yuz_knot")
    bell = _make_suzu_bell_dome(0.0, 0.0, radius=13.5, z_base=6.0, z_peak=16.8, cross_slit=True, n_seg=44)
    # Twin small cord-drop jump rings solidly anchored into knot bottom!
    drops = make_jump_ring_eyelet(-8.0, -15.5, outer_r=4.4, hole_r=2.0, z_base=-0.3, z_top=5.8) + make_jump_ring_eyelet(8.0, -15.5, outer_r=4.4, hole_r=2.0, z_base=-0.3, z_top=5.8)

    body = clip_flat_back_mm(mirror_x_union((bow_r - chk_r) + pleat_r) + knot + bell + drops)
    body = _make_hairclip_mount(body, cx=0.0, cy=0.0, z_thick=7.4, tunnel_w=10.0)
    return _ground_manifold(body)


def c034_h02_lantern_spirit_lapel_pin() -> mf.Manifold:
    """Ukinami Yuzuha's Chochin Pole-Lantern Spirit Lapel Pin (84 x 124 mm curved shrine-pole + ofuda tails, flat Z=0)."""
    # Iconic Japanese pole-hung chochin spirit lantern: plump oval lantern hung from an arching bamboo shrine pole + twin paper ofuda tails!
    cy_l = -4.0
    body_oval = _subdivide_polygon(_poly_circle(0.0, cy_l, 27.5, 30.0, n=52), max_edge=2.4)
    lantern = _beveled_poly(body_oval, z_thick=7.6, bevel=2.0, bot_bevel=0.45, center_peak_add=0.8, name="yuz_lan_b")
    lan_rim = _make_fluted_border_ring(body_oval, ring_w=4.0, z_foot=4.4, z_rim_in=9.8, z_rim_out=10.0, z_floor=8.0, n_u=20, max_edge=2.4, name="yuz_lan_r")

    rib_cuts = union_all([
        _chamfered_box(46.0 - 0.025 * ry * ry, 2.0, 2.2, bevel=0.35, cx=0.0, cy=cy_l + ry, z0=7.2)
        for ry in (-16.0, -8.0, 0.0, 8.0, 16.0)
    ])
    eye_r = _beveled_poly(_ensure_ccw(np.array([[5.5, cy_l + 9.0], [15.0, cy_l + 13.5], [13.0, cy_l + 5.0], [5.0, cy_l + 5.5]], dtype=np.float64)), z_thick=10.6, bevel=0.95, z_base=5.2, bot_bevel=0.0, name="yuz_sp_e")
    grin_poly = _ensure_ccw(np.array([
        [-14.5, cy_l - 4.0], [-9.0, cy_l - 11.5], [-3.5, cy_l - 6.0], [0.0, cy_l - 12.5], [3.5, cy_l - 6.0], [9.0, cy_l - 11.5], [14.5, cy_l - 4.0],
        [9.0, cy_l - 2.0], [3.5, cy_l - 1.0], [0.0, cy_l - 3.5], [-3.5, cy_l - 1.0], [-9.0, cy_l - 2.0],
    ], dtype=np.float64))
    grin = _beveled_poly(grin_poly, z_thick=10.4, bevel=0.85, z_base=5.4, bot_bevel=0.0, name="yuz_sp_g")

    # Top & bottom wooden lantern caps + asymmetric arching bamboo shrine carrying pole curving up & right to (+42, +58)!
    top_cap = _beveled_poly(_poly_rounded_rect(30.0, 10.0, 3.0, n_arc=5, cx=0.0, cy=cy_l + 31.0), z_thick=8.6, bevel=1.35, bot_bevel=0.40, name="yuz_tcap")
    bot_cap = _beveled_poly(_poly_rounded_rect(26.0, 9.5, 2.8, n_arc=5, cx=0.0, cy=cy_l - 31.0), z_thick=8.4, bevel=1.35, bot_bevel=0.40, name="yuz_bcap")
    pole_L = [(-22.0, 38.0), (0.0, 56.0), (26.0, 52.0), (42.0, 34.0)]
    pole_R = [(-18.0, 31.0), (0.0, 48.0), (20.0, 44.0), (35.0, 29.0)]
    pole_arch = clip_flat_back_mm(_make_curved_ribbon_pair(pole_L, pole_R, z_foot=4.2, z_peak=8.6, sharpness=0.62, n_s=36, n_u=14, z_base=0.0, name="yuz_pole"))
    pole_drop = _chamfered_box(7.4, 24.0, 7.2, bevel=1.2, cx=0.0, cy=40.0, z0=0.0)
    # Twin playful fluttering paper ofuda charm tails dangling beneath the lantern down to Y = -62 mm!
    ofuda_l = _beveled_poly(_ensure_ccw(np.array([[-11.0, -34.0], [-3.0, -34.0], [-14.0, -64.0], [-23.0, -60.0]], dtype=np.float64)), z_thick=5.8, bevel=1.0, bot_bevel=0.35, name="yuz_of_l")
    ofuda_r = _beveled_poly(_ensure_ccw(np.array([[3.0, -34.0], [11.0, -34.0], [21.0, -58.0], [12.0, -62.0]], dtype=np.float64)), z_thick=5.8, bevel=1.0, bot_bevel=0.35, name="yuz_of_r")

    body = clip_flat_back_mm((lantern - rib_cuts) + lan_rim + mirror_x_union(eye_r) + grin + top_cap + bot_cap + pole_arch + pole_drop + ofuda_l + ofuda_r)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 84.0, 124.0, z_floor_avail=6.8, cy_hint=cy_l)
    return _ground_manifold(body)


def c034_h03_sailorcollar_twincord_knot_buckle() -> mf.Manifold:
    """Ukinami Yuzuha's Twin-Cord Japanese Sailor-Collar Knot Buckle (92 x 96 mm Y-tassel knot silhouette, flat Z=0)."""
    # Sculpted mizuhiki sailor-scarf keeper ring at top + twin dynamic flared downward-sweeping cord tassel tails forming a bold Y!
    collar_ring = _make_fluted_border_ring(_poly_rounded_rect(44.0, 36.0, 12.0, n_arc=8, cx=0.0, cy=24.0), ring_w=5.0, z_foot=4.2, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.8, n_u=20, max_edge=2.2, name="yuz_sc_r")
    collar_core = _beveled_poly(_poly_rounded_rect(42.0, 34.0, 11.0, n_arc=8, cx=0.0, cy=24.0), z_thick=7.4, bevel=1.45, bot_bevel=0.40, name="yuz_sc_c")

    # Twin flared sailor-tie cord loops & diagonal ribbon-tails splaying outward to (±46, -46)!
    tail_r_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [4.0, 14.0], [18.0, 14.0], [46.0, -34.0], [34.0, -48.0], [22.0, -36.0], [16.0, -46.0], [4.0, -10.0],
    ], dtype=np.float64)), max_edge=2.2)
    tail_r = _beveled_poly(tail_r_poly, z_thick=6.4, bevel=1.35, bot_bevel=0.40, name="yuz_tl_r")
    # Sculpted braided rope cord rib curving down each tail + twin upturned mizuhiki loop wings on top!
    c_L = [(7.0, 14.0), (20.0, -8.0), (34.0, -36.0)]
    c_R = [(14.0, 12.0), (27.0, -10.0), (41.0, -36.0)]
    cord_r = clip_flat_back_mm(_make_curved_ribbon_pair(c_L, c_R, z_foot=5.2, z_peak=10.2, sharpness=0.68, n_s=28, n_u=14, z_base=2.0, name="yuz_cd_r"))
    wing_loop_r = _make_pierced_ring_toroid(27.5, 29.0, r_in=6.4, r_out=12.4, z_base=0.0, z_top=7.6, n_seg=36)

    # Central braided Japanese sailor-knot bead + crisp checkered collar tab!
    knot_gem = make_domed_bead_mm(0.0, 24.0, 10.2, 10.2, z_base=5.5, z_foot=8.8, z_peak=13.4, n_ang=28, n_rad=9)
    cord_beads = mirror_x_union(
        make_domed_bead_mm(25.0, -18.0, 4.4, 4.4, z_base=5.2, z_foot=8.0, z_peak=10.8, n_ang=20, n_rad=7)
        + make_domed_bead_mm(33.0, -33.0, 4.0, 4.0, z_base=5.2, z_foot=8.0, z_peak=10.6, n_ang=20, n_rad=7)
    )

    body = clip_flat_back_mm(collar_core + collar_ring + mirror_x_union(tail_r + cord_r + wing_loop_r) + knot_gem + cord_beads)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 92.0, 96.0, z_floor_avail=6.6, cy_hint=24.0)
    return _ground_manifold(body)


def c034_h04_curved_scalloped_wrist_charm_cuff() -> mf.Manifold:
    """Ukinami Yuzuha's Pierced Crescent-Wave Charm Cuff w/ Dangling Suzu Bell Drop (114 x 72 mm wave + pendant arc)."""
    # Dramatic arched festival-wave wrist cuff with 2 huge pierced wave cutouts + prominent bottom dangling shrine-bell pendant!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-57.0, 18.0], [-28.0, 26.0], [0.0, 22.0], [28.0, 26.0], [57.0, 18.0],
        [54.0, -4.0], [26.0, -10.0], [16.0, -14.0], [18.0, -34.0], [0.0, -46.0],
        [-18.0, -34.0], [-16.0, -14.0], [-26.0, -10.0], [-54.0, -4.0],
    ], dtype=np.float64)), max_edge=2.6)
    shell = _beveled_poly(outer, z_thick=5.8, bevel=1.35, bot_bevel=0.40, name="yuz_wc_sh")
    win_r = _beveled_slot_cutter(18.0, 11.0, 12.0, bevel=0.8, cx=33.0, cy=8.0, z0=-1.0)

    # Prominent spherical shrine suzu bell nestled in the dangling bottom pendant + flanking tanuki foliage leaves!
    bell = _make_suzu_bell_dome(0.0, -26.0, radius=13.2, z_base=4.5, z_peak=14.8, cross_slit=True, n_seg=40)
    leaf_r = build_laurel_leaf_blade(length_mm=22.0, width_mm=10.5, z_peak=5.2).rotate([0.0, 0.0, -82.0]).translate([8.0, 10.0, 4.4])
    pearls = union_all([
        make_domed_bead_mm(px, 19.0, 3.2, 3.2, z_base=4.5, z_foot=7.4, z_peak=10.0, n_ang=18, n_rad=7)
        for px in (-45.0, -16.0, 0.0, 16.0, 45.0)
    ])

    flat = clip_flat_back_mm((shell - mirror_x_union(win_r)) + bell + mirror_x_union(leaf_r) + pearls)
    brs = [
        _make_clean_underside_bridge(-48.0, 7.0, tun_w=10.5, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(48.0, 7.0, tun_w=10.5, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=44.0, r_vert=155.0, bridges=None, max_edge_mm=2.2)


def c034_p01_checkered_cardigan_button() -> mf.Manifold:
    """Ukinami Yuzuha's Recessed-Checkerboard Cardigan Button (26 mm dia, rear stitch tunnel)."""
    base = _beveled_poly(_poly_circle(0.0, 0.0, 13.0, 13.0, n=36), z_thick=5.6, bevel=1.0, bot_bevel=0.35, name="yuz_p1_b")
    cuts = union_all([
        _chamfered_box(4.6, 4.6, 2.0, bevel=0.25, cx=cx, cy=cy, z0=4.6)
        for (cx, cy) in [(-4.8, 4.8), (4.8, -4.8), (0.0, 0.0)]
    ])
    body = _apply_safe_rear_mount(clip_flat_back_mm(base - cuts), "stitch", 26.0, 26.0, z_floor_avail=4.6)
    return _ground_manifold(body)


def c034_p02_tanuki_leaf_hair_clip() -> mf.Manifold:
    """Ukinami Yuzuha's Stylized Tanuki Foliage Leaf Hairpin (48 x 26 mm, MW_66 hair-clip rear tunnel)."""
    poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-24.0, 0.0], [-10.0, 12.0], [10.0, 11.0], [24.0, 0.0], [10.0, -11.0], [-10.0, -12.0],
    ], dtype=np.float64)), max_edge=2.2)
    base = _beveled_poly(poly, z_thick=5.8, bevel=1.2, bot_bevel=0.35, name="yuz_p2_b")
    vein = _chamfered_box(34.0, 2.4, 2.2, bevel=0.35, cx=0.0, cy=0.0, z0=5.0)
    body = _make_hairclip_mount(clip_flat_back_mm(base + vein), cx=0.0, cy=0.0, z_thick=5.8, tunnel_w=8.4)
    return _ground_manifold(body)


def c034_p03_shrine_suzu_bell_drop() -> mf.Manifold:
    """Ukinami Yuzuha's Mini Shrine Suzu Bell Drop Charm (20 x 28 mm, top jump-ring eyelet)."""
    bell = _make_suzu_bell_dome(0.0, -2.0, radius=9.6, z_base=0.0, z_peak=8.8, cross_slit=True, n_seg=32)
    eye = make_jump_ring_eyelet(0.0, 10.0, outer_r=4.4, hole_r=2.0, z_base=-0.3, z_top=5.2)
    return _ground_manifold(clip_flat_back_mm(bell + eye))


def c034_p04_spookshack_bag_charm_tag() -> mf.Manifold:
    """Ukinami Yuzuha's Wooden-Ema Plaque Spook Shack Charm Tag (34 x 44 mm, top eyelet)."""
    poly = _ensure_ccw(np.array([[-17.0, 8.0], [0.0, 18.0], [17.0, 8.0], [15.0, -18.0], [-15.0, -18.0]], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.6, bevel=1.1, bot_bevel=0.35, name="yuz_p4_b")
    rim = _make_fluted_border_ring(poly, ring_w=3.2, z_foot=3.6, z_rim_in=7.4, z_rim_out=7.6, z_floor=6.0, n_u=14, max_edge=2.0, name="yuz_p4_r")
    eye = make_jump_ring_eyelet(0.0, 21.0, outer_r=4.6, hole_r=2.1, z_base=-0.3, z_top=5.2)
    return _ground_manifold(clip_flat_back_mm(base + rim + eye))


# ===========================================================================
# C035 — ANTON IVANOV & BEN BIGGER (Belobog Heavy Industries)
# ===========================================================================
def c035_h01_anton_spiral_drillbit_bandana_crest() -> mf.Manifold:
    """Anton Ivanov's Forked-Wrench Spiral Drill-Bit Bandana Crest (184 x 68 mm tall-auger + open wrench jaws, flat Z=0)."""
    # Iconic "BRO" ultra-wide slim headband bar ending in big open forked wrench jaws + massive circular drill hub (R=34 mm)!
    bar_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-92.0, 22.0], [-68.0, 26.0], [-56.0, 12.0], [-24.0, 13.0], [0.0, 34.0], [24.0, 13.0],
        [56.0, 12.0], [68.0, 26.0], [92.0, 22.0], [74.0, 8.0], [74.0, -8.0], [92.0, -22.0],
        [68.0, -26.0], [56.0, -12.0], [24.0, -13.0], [0.0, -34.0], [-24.0, -13.0],
        [-56.0, -12.0], [-68.0, -26.0], [-92.0, -22.0], [-74.0, -8.0], [-74.0, 8.0],
    ], dtype=np.float64)), max_edge=2.8)
    plate = _beveled_poly(bar_poly, z_thick=6.8, bevel=1.45, bot_bevel=0.40, name="ant_dr_pl")
    hub_base = _beveled_poly(_poly_circle(0.0, 0.0, 32.0, 32.0, n=48), z_thick=7.4, bevel=1.4, bot_bevel=0.40, name="ant_dr_hb")
    slot_r = _beveled_slot_cutter(20.0, 8.0, 12.0, bevel=0.7, cx=44.0, cy=0.0, z0=-1.0)

    drill_parts = []
    for k in range(5):
        r0 = 26.5 - k * 4.4
        r1 = max(3.8, r0 - 3.8)
        z0 = 5.4 + k * 4.5
        gear_ring = _beveled_poly(_gear_polygon(6, r1, r0 + 2.0, tooth_frac=0.52), z_thick=4.8, bevel=0.95, z_base=z0, bot_bevel=0.25, name=f"ant_aug_{k}")
        drill_parts.append(gear_ring.rotate([0.0, 0.0, k * 24.0]))
    tip_dome = make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=25.0, z_foot=27.0, z_peak=29.8, n_ang=24, n_rad=7)
    bolts = union_all([
        _make_slotted_screw_head(sx * bx, sy * by, 3.2, 5.2, 10.6, 25.0 * sx, 24)
        for sx in (-1.0, 1.0) for (bx, by, sy) in [(66.0, 14.0, 1.0), (66.0, 14.0, -1.0)]
    ])

    body = clip_flat_back_mm((plate + hub_base - mirror_x_union(slot_r)) + union_all(drill_parts) + tip_dome + bolts)
    body = _apply_safe_rear_mount(body, "magnet", 184.0, 68.0, z_floor_avail=6.2, cy_hint=0.0)
    return _ground_manifold(body)


def c035_h02_anton_industrial_rivet_belt_buckle() -> mf.Manifold:
    """Anton Ivanov's Pierced Structural Steel I-Beam Belt Buckle (160 x 96 mm deep-waist pierced I-girder, flat Z=0)."""
    # Deeply waisted Belobog structural I-beam girder with 4 HUGE pierced girder truss windows & revolved boiler rivets!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-80.0, 48.0], [80.0, 48.0], [80.0, 22.0], [36.0, 14.0], [36.0, -14.0], [80.0, -22.0],
        [80.0, -48.0], [-80.0, -48.0], [-80.0, -22.0], [-36.0, -14.0], [-36.0, 14.0], [-80.0, 22.0],
    ], dtype=np.float64)), max_edge=4.4)
    girder = _beveled_poly(outer, z_thick=8.0, bevel=1.6, bot_bevel=0.45, name="ant_ib_g")

    # 4 HUGE pierced structural girder windows (2 upper, 2 lower flanking central gear!)
    cuts_r = union_all([
        _beveled_slot_cutter(26.0, 14.0, 14.0, bevel=0.9, cx=45.0, cy=cy, z0=-1.0)
        for cy in (30.0, -30.0)
    ])
    gear_boss = _beveled_poly(_gear_polygon(10, 20.0, 26.0, tooth_frac=0.46), z_thick=12.6, bevel=1.4, z_base=3.0, bot_bevel=0.0, name="ant_ib_gr")
    hub_ring = _make_fluted_border_ring(_poly_circle(0.0, 0.0, 18.0, 18.0, n=44), ring_w=3.8, z_foot=9.2, z_rim_in=14.4, z_rim_out=14.6, z_floor=12.6, n_u=18, max_edge=2.2, name="ant_ib_hr")
    hub_bolt = _make_slotted_screw_head(0.0, 0.0, 10.5, 9.6, 16.4, 35.0, 36)

    rivs = union_all([
        _make_slotted_screw_head(sx * bx, sy * 36.0, 3.8, 6.2, 12.6, 30.0 * sx, 28)
        for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for bx in (68.0, 22.0)
    ])
    side_domes = mirror_x_union(make_domed_bead_mm(29.0, 0.0, 5.2, 5.2, z_base=5.8, z_foot=8.2, z_peak=12.2, n_ang=24, n_rad=8))

    body = clip_flat_back_mm((girder - mirror_x_union(cuts_r)) + gear_boss + hub_ring + hub_bolt + rivs + side_domes)
    body = _apply_safe_rear_mount(body, "magnet_stitch", 160.0, 96.0, z_floor_avail=7.2, cy_hint=0.0)
    return _ground_manifold(body)


def c035_h03_ben_hazardstripe_steel_ledger_badge() -> mf.Manifold:
    """Ben Bigger's Ring-Bound Steel Ledger Clipboard Badge (84 x 136 mm tall clipboard + 3 spiral binder rings, flat Z=0)."""
    # Tall forged accountant steel ledger clipboard with giant pierced top hanger arch + 3 protruding spiral binder rings along left edge!
    board_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-30.0, 38.0], [-22.0, 46.0], [34.0, 46.0], [42.0, 38.0],
        [42.0, -52.0], [34.0, -60.0], [-22.0, -60.0], [-30.0, -52.0],
    ], dtype=np.float64)), max_edge=2.8)
    board = _beveled_poly(board_poly, z_thick=7.2, bevel=1.45, bot_bevel=0.40, name="ben_led_b")
    rim = _make_fluted_border_ring(board_poly, ring_w=4.4, z_foot=4.2, z_rim_in=9.6, z_rim_out=9.8, z_floor=7.8, n_u=18, max_edge=2.8, name="ben_led_r")

    # 3 protruding pierced steel ledger binder rings along the left spine (unmistakable asymmetric ledger notebook silhouette!)
    binder_rings = union_all([
        _make_pierced_ring_toroid(-33.5, ry, r_in=5.4, r_out=10.2, z_base=0.0, z_top=8.2, n_seg=32)
        for ry in (22.0, -8.0, -38.0)
    ])

    # Giant forged steel top clipboard clamp & large open hanging ring arch up to Y = +74 mm!
    clamp_bar = _chamfered_box(42.0, 14.0, 11.4, bevel=1.6, cx=6.0, cy=45.0, z0=0.0)
    clamp_ring = _make_pierced_ring_toroid(6.0, 61.0, r_in=8.8, r_out=14.6, z_base=0.0, z_top=8.4, n_seg=40)
    clamp_bolts = _make_slotted_screw_head(-8.0, 45.0, 3.0, 8.2, 13.0, 20.0, 24) + _make_slotted_screw_head(20.0, 45.0, 3.0, 8.2, 13.0, -20.0, 24)

    bhi_txt = _make_extruded_text("BHI", font_size=18.0, height=2.6, max_w=46.0, max_h=16.0).translate([6.0, 22.0, 6.6])
    cells = union_all([
        _chamfered_box(8.6, 6.2, 2.4, bevel=0.45, cx=cx + 6.0, cy=cy, z0=6.6)
        for cx in (-15.5, -5.0, 5.0, 15.5) for cy in (4.0, -6.5)
    ])
    haz_cuts = union_all([
        _chamfered_box(5.0, 21.0, 2.6, bevel=0.4, cx=0.0, cy=0.0, z0=6.2)
        .rotate([0.0, 0.0, -32.0])
        .translate([hx + 6.0, -34.0, 0.0])
        for hx in (-18.0, -9.0, 0.0, 9.0, 18.0)
    ])
    corner_rivs = _make_slotted_screw_head(-18.0, -48.0, 2.8, 5.2, 10.6, 20.0, 24) + _make_slotted_screw_head(30.0, -48.0, 2.8, 5.2, 10.6, -20.0, 24)

    body = clip_flat_back_mm((board + rim - haz_cuts) + binder_rings + clamp_bar + clamp_ring + clamp_bolts + bhi_txt + cells + corner_rivs)
    body = _apply_safe_rear_mount(body, "brooch_magnet", 84.0, 136.0, z_floor_avail=6.4, cy_hint=-8.0)
    return _ground_manifold(body)


def c035_h04_curved_ben_belobog_collar_plate() -> mf.Manifold:
    """Ben Bigger's Deep-U Horseshoe Heavy Riveted Belobog Collar Plate (174 x 86 mm open-U gorget arc)."""
    # Massive open-U horseshoe steel work-coat collar wrapping high around the neck (deep open U cutout down to Y=-6 mm!)
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-87.0, 40.0], [-56.0, 46.0], [-42.0, 14.0], [-22.0, -4.0], [22.0, -4.0],
        [42.0, 14.0], [56.0, 46.0], [87.0, 40.0], [82.0, -8.0], [52.0, -32.0],
        [20.0, -40.0], [-20.0, -40.0], [-52.0, -32.0], [-82.0, -8.0],
    ], dtype=np.float64)), max_edge=2.8)
    shell = _beveled_poly(outer, z_thick=6.4, bevel=1.6, bot_bevel=0.45, name="ben_gor_sh")

    # Stepped center armor apron shield + 3 Belobog heavy weld ribs + 6 giant domed boiler rivets!
    apron = _beveled_poly(_ensure_ccw(np.array([[-26.0, -6.0], [26.0, -6.0], [20.0, -34.0], [-20.0, -34.0]], dtype=np.float64)), z_thick=10.6, bevel=1.5, z_base=2.5, bot_bevel=0.0, name="ben_gor_ap")
    chev_bars = union_all([
        _chamfered_box(30.0, 4.0, 2.8, bevel=0.5, cx=0.0, cy=cy, z0=9.8)
        for cy in (-12.0, -20.0, -28.0)
    ])
    rivs = union_all([
        make_domed_bead_mm(sx * rx, ry, 4.4, 4.4, z_base=4.8, z_foot=8.2, z_peak=12.0, n_ang=24, n_rad=8)
        for sx in (-1.0, 1.0) for (rx, ry) in [(68.0, 30.0), (66.0, 2.0), (46.0, -18.0)]
    ])

    flat = clip_flat_back_mm(shell + apron + chev_bars + rivs)
    brs = [
        _make_clean_underside_bridge(-62.0, 10.0, tun_w=13.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(62.0, 10.0, tun_w=13.0, tun_h=2.8, length=10.0, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=100.0, r_vert=180.0, bridges=None, max_edge_mm=2.5)


def c035_p01_belobog_boiler_rivet_stud() -> mf.Manifold:
    """Belobog Oversized Forged Boiler-Head Rivet Stud (28 mm dia, rear stitch tunnel)."""
    base = _beveled_poly(_poly_circle(0.0, 0.0, 14.0, 14.0, n=36), z_thick=5.2, bevel=1.0, bot_bevel=0.35, name="bhi_p1_b")
    dome = make_domed_bead_mm(0.0, 0.0, 9.8, 9.8, z_base=3.8, z_foot=5.2, z_peak=10.4, n_ang=28, n_rad=9)
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + dome), "stitch", 28.0, 28.0, z_floor_avail=4.8)
    return _ground_manifold(body)


def c035_p02_heavy_workcoat_d_shackle() -> mf.Manifold:
    """Belobog Heavy Clevis D-Shackle Work-Coat Harness Clip (44 x 38 mm, pierced)."""
    ring = _make_pierced_ring_toroid(0.0, 4.0, r_in=10.5, r_out=18.5, z_base=0.0, z_top=8.2, n_seg=40)
    pin = _chamfered_box(44.0, 9.6, 8.2, bevel=1.4, cx=0.0, cy=-12.0, z0=0.0)
    bolts = _hex_bolt_boss(-18.0, -12.0, 2.8, 5.5, 9.8) + _hex_bolt_boss(18.0, -12.0, 2.8, 5.5, 9.8)
    return _ground_manifold(clip_flat_back_mm(ring + pin + bolts))


def c035_p03_anton_bicep_strap_buckle() -> mf.Manifold:
    """Anton's Rugged Chamfered Bicep/Wrist Webbing Strap Buckle (48 x 32 mm, pierced)."""
    outer = _poly_rounded_rect(48.0, 32.0, 5.5, n_arc=6)
    base = _beveled_poly(outer, z_thick=7.4, bevel=1.3, bot_bevel=0.40, name="bhi_p3_b")
    s1 = _beveled_slot_cutter(7.5, 20.0, 14.0, bevel=0.8, cx=-13.5, cy=0.0, z0=-2.0)
    s2 = _beveled_slot_cutter(7.5, 20.0, 14.0, bevel=0.8, cx=13.5, cy=0.0, z0=-2.0)
    bar = _chamfered_box(12.0, 24.0, 3.0, bevel=0.5, cx=0.0, cy=0.0, z0=6.2)
    riv = _make_slotted_screw_head(0.0, 0.0, 4.4, 7.0, 10.6, 25.0, 24)
    return _ground_manifold(clip_flat_back_mm((base - s1 - s2) + bar + riv))


def c035_p04_ben_ledger_chain_link() -> mf.Manifold:
    """Ben's Heavy Welded-Style Industrial Ledger Chain Link (46 x 26 mm, pierced)."""
    outer = _poly_rounded_rect(46.0, 26.0, 12.0, n_arc=8)
    base = _beveled_poly(outer, z_thick=7.4, bevel=1.5, bot_bevel=0.45, name="bhi_p4_b")
    hole = _beveled_slot_cutter(26.0, 10.5, 14.0, bevel=0.9, cx=0.0, cy=0.0, z0=-2.0)
    stud = _chamfered_box(5.0, 14.0, 5.8, bevel=0.8, cx=0.0, cy=0.0, z0=0.8)
    return _ground_manifold(clip_flat_back_mm((base - hole) + stud))


# ===========================================================================
# C036 — NEKOMATA (NEKOMIYA MANA) (Cunning Hares)
# ===========================================================================
def c036_h01_cybercat_barcode_triangular_hairclip() -> mf.Manifold:
    """Nekomata's Cyber-Cat Triangular Barcode Hair-Clip (94 x 66 mm notched asymmetric cyber triangle, flat Z=0)."""
    # Sleek asymmetric cyberpunk cat-ear notched triangle with crisp variable-width recessed barcode lines & cyber-cat eye boss!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-47.0, -24.0], [-22.0, 34.0], [-8.0, 34.0], [47.0, -14.0], [40.0, -30.0],
        [16.0, -24.0], [8.0, -32.0], [-40.0, -32.0],
    ], dtype=np.float64)), max_edge=2.2)
    plate = _beveled_poly(outer, z_thick=6.8, bevel=1.45, bot_bevel=0.40, name="nek_bc_pl")
    rim = _make_fluted_border_ring(outer, ring_w=4.2, z_foot=3.8, z_rim_in=9.2, z_rim_out=9.4, z_floor=7.6, n_u=18, max_edge=2.2, name="nek_bc_rim")

    # Authentic variable-width recessed cyberpunk barcode stripes on the right flank (crisp paint V-grooves!)
    bar_spec = [(2.0, 2.0), (6.5, 3.6), (12.0, 1.8), (16.5, 4.2), (22.5, 2.0), (27.5, 3.0)]
    barcode_cuts = union_all([
        _chamfered_box(bw, 22.0 - 0.35 * bx, 2.4, bevel=0.30, cx=bx, cy=-10.0, z0=5.8)
        for (bx, bw) in bar_spec
    ])
    # Raised revolved cyber-cat ocular iris lens ring + sculpted C^2 circuit arc ribbon + slotted micro-screws!
    cat_ring = _make_fluted_border_ring(_poly_circle(-16.0, -4.0, 15.2, 13.4, n=40), ring_w=3.6, z_foot=4.8, z_rim_in=10.8, z_rim_out=11.0, z_floor=9.0, n_u=18, max_edge=2.0, name="nek_cat_r")
    cat_dome = make_domed_bead_mm(-16.0, -4.0, 9.6, 8.2, z_base=5.2, z_foot=8.0, z_peak=11.6, n_ang=28, n_rad=9)
    cat_pupil = make_faceted_diamond_gem_mm(-16.0, -4.0, 3.4, 8.2, z_base=7.8, z_girdle=11.2, z_apex=14.2)
    arc_L = [(-26.0, 22.0), (-6.0, 16.0), (16.0, 4.0), (34.0, -10.0)]
    arc_R = [(-29.0, 17.0), (-9.0, 11.0), (12.0, -1.0), (30.0, -15.0)]
    circ_rib = clip_flat_back_mm(_make_curved_ribbon_pair(arc_L, arc_R, z_foot=5.4, z_peak=9.8, sharpness=0.70, n_s=32, n_u=14, z_base=2.0, name="nek_circ"))
    corner_hole = mf.Manifold.cylinder(14.0, 3.6, 3.6, circular_segments=24).translate([-15.0, 20.5, -2.0])
    rivs = (
        _make_slotted_screw_head(-35.0, -19.0, 2.8, 4.8, 9.4, 25.0, 24)
        + _make_slotted_screw_head(33.0, -18.0, 2.8, 4.8, 9.4, -20.0, 24)
        + _make_slotted_screw_head(-4.0, -22.0, 2.6, 4.8, 9.2, 45.0, 24)
    )

    body = clip_flat_back_mm((plate + rim - barcode_cuts - corner_hole) + cat_ring + cat_dome + cat_pupil + circ_rib + rivs)
    body = _make_hairclip_mount(body, cx=-8.0, cy=-10.0, z_thick=6.6, tunnel_w=9.4)
    return _ground_manifold(body)


def c036_h02_curved_collarbell_choker_medallion() -> mf.Manifold:
    """Nekomata's Curved Collar-Bell Cyber-Neko Choker Medallion (128 x 68 mm neck arch + big hanging suzu bell)."""
    # Segmented curved cyber-cat choker strap arch dipping into a dramatic large suspended cat-collar suzu bell pendant!
    strap = _subdivide_polygon(_ensure_ccw(np.array([
        [-64.0, 24.0], [-24.0, 18.0], [0.0, 15.0], [24.0, 18.0], [64.0, 24.0],
        [62.0, 2.0], [24.0, -4.0], [0.0, -8.0], [-24.0, -4.0], [-62.0, 2.0],
    ], dtype=np.float64)), max_edge=2.4)
    strap_m = _beveled_poly(strap, z_thick=6.0, bevel=1.35, bot_bevel=0.40, name="nek_chk_st")
    strap_rim = _make_fluted_border_ring(strap, ring_w=3.8, z_foot=3.2, z_rim_in=8.0, z_rim_out=8.2, z_floor=6.4, n_u=16, max_edge=2.4, name="nek_chk_rm")

    # Prominent hanging circular cat-bell pendant drop centered at (0, -22) linked by a stout collar shackle!
    shackle = _chamfered_box(16.0, 18.0, 8.2, bevel=1.35, cx=0.0, cy=-6.0, z0=0.0)
    bell_back = _beveled_poly(_poly_circle(0.0, -24.0, 21.0, 21.0, n=44), z_thick=6.6, bevel=1.5, bot_bevel=0.45, name="nek_bell_b")
    bell_dome = _make_suzu_bell_dome(0.0, -24.0, radius=18.2, z_base=5.2, z_peak=19.2, cross_slit=True, n_seg=48)
    # Flanking segmented cyber-strap tech studs & barcode ribs!
    tech_r = union_all([
        _chamfered_box(4.4, 15.0, 2.8, bevel=0.45, cx=tx, cy=10.0, z0=5.0)
        for tx in (28.0, 40.0, 52.0)
    ])
    rivs = mirror_x_union(make_domed_bead_mm(20.0, 7.0, 3.0, 3.0, z_base=4.5, z_foot=7.4, z_peak=9.8, n_ang=20, n_rad=7))

    flat = clip_flat_back_mm(strap_m + strap_rim + shackle + bell_back + bell_dome + mirror_x_union(tech_r) + rivs)
    brs = [
        _make_clean_underside_bridge(-42.0, 11.0, tun_w=10.5, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
        _make_clean_underside_bridge(42.0, 11.0, tun_w=10.5, tun_h=2.5, length=8.8, axis="y", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=72.0, r_vert=155.0, bridges=None, max_edge_mm=2.0)


def c036_h03_jagged_kunaisheath_belt_buckle() -> mf.Manifold:
    """Nekomata's Asymmetric Jagged Split-Blade Kunai-Sheath Belt Buckle (168 x 78 mm kunai-ring + double-fang tip, flat Z=0)."""
    # Dramatic asymmetric street-ninja kunai silhouette: giant pierced kunai ring-pommel on left + split double-blade fangs on right!
    sheath_poly = _subdivide_polygon(_ensure_ccw(np.array([
        [-52.0, 11.2], [-22.2, 16.0], [-4.0, 33.4], [14.0, 20.0], [78.0, 37.6], [50.0, 8.2],
        [84.0, -6.0], [42.0, -14.2], [64.0, -33.6], [10.0, -22.0], [-14.2, -30.0], [-52.0, -11.2],
    ], dtype=np.float64)), max_edge=2.6)
    plate = _beveled_poly(sheath_poly, z_thick=7.4, bevel=1.55, bot_bevel=0.0, name="nek_kun_pl")

    # Giant pierced kunai ring-pommel projecting cleanly on the LEFT at X = -64 mm!
    ring_l = _make_pierced_ring_toroid(-64.0, 0.0, r_in=11.0, r_out=18.5, z_base=0.0, z_top=8.2, n_seg=44)
    # Sculpted curved blade fuller spines along upper & lower kunai fang tips!
    f1_L = [(-18.0, 8.0), (22.0, 16.0), (66.0, 30.0)]
    f1_R = [(-18.0, 1.0), (22.0, 9.0), (60.0, 22.0)]
    f2_L = [(-10.0, -4.0), (26.0, -10.0), (54.0, -24.0)]
    f2_R = [(-10.0, -11.0), (24.0, -17.0), (48.0, -30.0)]
    spines = (
        clip_flat_back_mm(_make_curved_ribbon_pair(f1_L, f1_R, z_foot=5.6, z_peak=11.0, sharpness=0.76, n_s=30, n_u=14, z_base=2.0, name="nek_ks1"))
        + clip_flat_back_mm(_make_curved_ribbon_pair(f2_L, f2_R, z_foot=5.6, z_peak=10.6, sharpness=0.76, n_s=28, n_u=14, z_base=2.0, name="nek_ks2"))
    )
    core_ring = _make_fluted_border_ring(_poly_circle(-10.0, 0.0, 16.5, 16.5, n=40), ring_w=3.6, z_foot=5.2, z_rim_in=11.0, z_rim_out=11.2, z_floor=9.2, n_u=18, max_edge=2.2, name="nek_kun_cr")
    core_diamond = make_faceted_diamond_gem_mm(-10.0, 0.0, 9.5, 12.5, z_base=6.4, z_girdle=10.4, z_apex=13.8)
    bolts = union_all([
        _make_slotted_screw_head(bx, by, 2.8, 5.2, 10.2, 25.0, 24)
        for (bx, by) in [(-38.0, 0.0), (24.0, 4.0), (34.0, -8.0)]
    ])

    body = clip_flat_back_mm(plate + ring_l + spines + core_ring + core_diamond + bolts)
    body = _apply_safe_rear_mount(body, "magnet", 168.0, 78.0, z_floor_avail=6.6, cy_hint=0.0)
    return _ground_manifold(body)


def c036_h04_curved_streetacrobat_dualstrap_wristguard() -> mf.Manifold:
    """Nekomata's Asymmetric Z-Slash Dual-Strap Curved Cyber Wrist Guard (104 x 134 mm Z-brace + cat-ear crown arc)."""
    # Dynamic asymmetric Z-slash cyber wrist guard: staggered upper-left & lower-right straps linked by bold diagonal slash spine + top cat ears!
    outer = _subdivide_polygon(_ensure_ccw(np.array([
        [-52.0, 62.0], [-14.0, 62.0], [-4.0, 44.0], [18.0, 66.0], [34.0, 42.0],
        [18.0, 14.0], [52.0, -24.0], [52.0, -64.0], [14.0, -64.0], [0.0, -40.0],
        [-22.0, -64.0], [-42.0, -40.0], [-16.0, -10.0], [-52.0, 28.0],
    ], dtype=np.float64)), max_edge=3.0)
    shell = _beveled_poly(outer, z_thick=6.0, bevel=1.4, bot_bevel=0.40, name="nek_wg_sh")

    # Crisp pierced diagonal strap slots inside the staggered upper-left & lower-right cyber cuffs!
    cuts = (
        _beveled_slot_cutter(18.0, 10.5, 12.0, bevel=0.8, cx=-30.0, cy=45.0, z0=-1.0)
        + _beveled_slot_cutter(18.0, 10.5, 12.0, bevel=0.8, cx=30.0, cy=-46.0, z0=-1.0)
    )
    bridge_ring = _make_fluted_border_ring(_poly_circle(0.0, 0.0, 16.5, 19.5, n=40), ring_w=3.6, z_foot=4.8, z_rim_in=10.6, z_rim_out=10.8, z_floor=8.8, n_u=16, max_edge=2.4, name="nek_wg_br")
    paw_dot = make_domed_bead_mm(0.0, -3.5, 6.4, 5.4, z_base=5.2, z_foot=8.0, z_peak=12.4, n_ang=24, n_rad=8)
    paw_toes = union_all([
        make_domed_bead_mm(tx, ty, 2.5, 2.9, z_base=5.2, z_foot=8.0, z_peak=11.6, n_ang=18, n_rad=6)
        for (tx, ty) in [(-6.8, 5.5), (0.0, 8.8), (6.8, 5.5)]
    ])
    rivs = union_all([
        _make_slotted_screw_head(rx, ry, 2.8, 4.8, 9.6, 25.0, 24)
        for (rx, ry) in [(-42.0, 45.0), (42.0, -46.0), (16.0, 46.0), (-22.0, -46.0)]
    ])

    flat = clip_flat_back_mm((shell - cuts) + bridge_ring + paw_dot + paw_toes + rivs)
    brs = [
        _make_clean_underside_bridge(-8.0, 32.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="x", base_embed=1.4),
        _make_clean_underside_bridge(8.0, -32.0, tun_w=11.0, tun_h=2.6, length=9.2, axis="x", base_embed=1.4),
    ]
    return apply_mw99_dome_wrap(union_all([flat] + brs), r_horiz=48.0, r_vert=175.0, bridges=None, max_edge_mm=2.7)


def c036_p01_cunninghares_catface_pin() -> mf.Manifold:
    """Nekomata's Geometric Stylized Cat-Head Enamel Pin (34 x 32 mm, rear magnet pocket)."""
    poly = _ensure_ccw(np.array([
        [-15.0, 16.0], [-5.0, 9.0], [5.0, 9.0], [15.0, 16.0], [17.0, -2.0], [9.0, -14.0], [-9.0, -14.0], [-17.0, -2.0],
    ], dtype=np.float64))
    base = _beveled_poly(poly, z_thick=5.4, bevel=1.05, bot_bevel=0.35, name="nek_p1_b")
    eyes = mirror_x_union(make_domed_bead_mm(6.5, -1.0, 3.2, 2.4, z_base=3.8, z_foot=5.4, z_peak=7.6, n_ang=18, n_rad=6))
    body = _apply_safe_rear_mount(clip_flat_back_mm(base + eyes), "magnet", 34.0, 32.0, z_floor_avail=5.0, cy_hint=-2.0)
    return _ground_manifold(body)


def c036_p02_kunai_ring_zip_pull() -> mf.Manifold:
    """Nekomata's Miniature Circular-Pommel Kunai Zipper Pull Fob (20 x 52 mm, pierced ring)."""
    blade = _beveled_poly(_ensure_ccw(np.array([[0.0, -26.0], [10.0, -6.0], [4.5, 8.0], [-4.5, 8.0], [-10.0, -6.0]], dtype=np.float64)), z_thick=5.6, bevel=1.15, bot_bevel=0.35, name="nek_p2_b")
    ring = _make_pierced_ring_toroid(0.0, 16.0, r_in=4.8, r_out=9.2, z_base=0.0, z_top=5.6, n_seg=32)
    return _ground_manifold(clip_flat_back_mm(blade + ring))


def c036_p03_street_shorts_tab_buckle() -> mf.Manifold:
    """Nekomata's Chunky Cyber-Streetwear Shorts Belt Clasp (44 x 28 mm, pierced)."""
    base = _beveled_poly(_poly_rounded_rect(44.0, 28.0, 5.5, n_arc=6), z_thick=6.8, bevel=1.2, bot_bevel=0.35, name="nek_p3_b")
    s1 = _beveled_slot_cutter(7.0, 16.0, 12.0, bevel=0.75, cx=-12.5, cy=0.0, z0=-2.0)
    s2 = _beveled_slot_cutter(7.0, 16.0, 12.0, bevel=0.75, cx=12.5, cy=0.0, z0=-2.0)
    dot = make_domed_bead_mm(0.0, 0.0, 4.6, 4.6, z_base=5.0, z_foot=6.8, z_peak=9.2, n_ang=20, n_rad=7)
    return _ground_manifold(clip_flat_back_mm((base - s1 - s2) + dot))


def c036_p04_barcode_tag_ankle_clip() -> mf.Manifold:
    """Nekomata's Mini Rectangular Barcode Techwear Strap Clip (38 x 22 mm, rear stitch tunnel)."""
    base = _beveled_poly(_poly_rounded_rect(38.0, 22.0, 3.0, n_arc=4), z_thick=5.6, bevel=0.95, bot_bevel=0.35, name="nek_p4_b")
    cuts = union_all([_chamfered_box(w, 12.0, 2.0, bevel=0.25, cx=cx, cy=0.0, z0=4.6) for (cx, w) in [(-10.0, 2.0), (-5.0, 3.4), (0.5, 1.8), (5.5, 3.2), (10.5, 2.0)]])
    body = _apply_safe_rear_mount(clip_flat_back_mm(base - cuts), "stitch", 38.0, 22.0, z_floor_avail=4.4)
    return _ground_manifold(body)


# ===========================================================================
# COMPLETE BATCH 3 CHARACTER SPECS (`C027`–`C036`, 10 Agents, 82 Unique STLs!)
# ===========================================================================
ZZZ_B3_CHARACTER_SPECS: list[dict[str, Any]] = [
    {
        "code": "C027",
        "slug": "Von_Lycaon",
        "name": "Von Lycaon (Victoria Housekeeping Co.)",
        "palette": ["#2A303C", "#D4B36A"],
        "plate_groups": [
            ("main", "Gunmetal Butler Heroes & Eyepatch", "#2A303C", 1),
            ("accent", "Victorian Brass Buckles & Buttons", "#D4B36A", 2),
        ],
        "notes": (
            "Complete Victoria Housekeeping Co. wolf-butler hardware kit: ergonomic unilateral mechanical "
            "eyepatch/visor (`H01a` Rigged + `H01b` Clean, exact `+2` genus lock, `0.0000 mm` front poke, "
            "`0.00 mm²` uncovered-eye intrusion), pierced H-frame multi-belt cross-chest harness buckle, "
            "curved double-ring choker clasp, and Victorian pocket-watch tailcoat fob."
        ),
        "parts": [
            {"id": "H01a", "slug": "Curved_Butler_Unilateral_Eyepatch_Rigged", "qty": 1, "hero": True, "curved": True, "needs_supports": True, "zone": "Right Eye / Mechanical Butler Visor", "mount": "2x Hidden Underside Elastic Strap Bridges (Exact +2 Genus Lock, 0 Poke)", "plate_group": "main", "expected_n_bridges": 2, "builder": lambda: c027_h01_butler_unilateral_eyepatch(with_rig=True)},
            {"id": "H01b", "slug": "Curved_Butler_Unilateral_Eyepatch_Clean", "qty": 1, "hero": True, "curved": True, "optional_clean": True, "needs_supports": True, "zone": "Right Eye / Mechanical Butler Visor (Clean Shell)", "mount": "Optional Clean Smooth Back (DIY Foam/Strap Mount)", "plate_group": "main", "builder": lambda: c027_h01_butler_unilateral_eyepatch(with_rig=False)},
            {"id": "H02", "slug": "MultiBelt_Harness_Chest_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Multi-Belt Butler Harness", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket + 4x Webbing Slots", "plate_group": "accent", "builder": c027_h02_multibelt_harness_chest_buckle},
            {"id": "H03", "slug": "Curved_DoubleRing_Collar_Clasp", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Neck / Mechanical Choker Collar", "mount": "2x Hidden Underside Choker Elastic Bridges", "plate_group": "main", "builder": c027_h03_curved_double_ring_collar_clasp},
            {"id": "H04", "slug": "Victorian_PocketWatch_Tailcoat_Crest", "qty": 1, "hero": True, "curved": False, "zone": "Waistcoat / Tailcoat Fob", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket + Top Bow Bail", "plate_group": "accent", "builder": c027_h04_victorian_pocketwatch_tailcoat_crest},
            {"id": "P01", "slug": "Harness_Roller_Belt_Buckle", "qty": 4, "zone": "Chest & Leg Leather Harness Straps", "mount": "Pierced 20mm Webbing Frame + Tongue Bar", "plate_group": "accent", "builder": c027_p01_harness_roller_belt_buckle},
            {"id": "P02", "slug": "Tailcoat_Gothic_Button_Stud", "qty": 6, "zone": "Tailcoat Front & Cuffs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c027_p02_tailcoat_gothic_button_stud},
            {"id": "P03", "slug": "Collar_Lapel_WolfCrest_Pin", "qty": 2, "zone": "Tailcoat Collar Lapels", "mount": "Rear Ø6x2mm Magnet Pocket", "plate_group": "main", "builder": c027_p03_collar_lapel_wolfcrest_pin},
            {"id": "P04", "slug": "Butler_Harness_Strap_Keeper", "qty": 6, "zone": "Leather Harness Keepers", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "main", "builder": c027_p04_butler_harness_strap_keeper},
        ],
        "flagged": [
            {"name": "Sculpted Wolf Ears Pair", "print_qty": 2, "ref_file": "w10_von_lycaon_agent_von_lycaon_portrait.jpg", "crop_frac": (0.44, 0.01, 0.78, 0.25), "reason": "Organic furry wolf ears — best crafted in faux fur/EVA or manual organic sculpt (0 Tripo)."},
            {"name": "Articulated Prosthetic Wolf Legs", "print_qty": 2, "ref_file": "w10_von_lycaon_agent_von_lycaon_portrait.jpg", "crop_frac": (0.24, 0.48, 0.96, 0.98), "reason": "Full-length anatomical mechanical digitigrade leg prosthetics exceed costume accessory scope."},
        ],
    },
    {
        "code": "C028",
        "slug": "Piper_Wheel",
        "name": "Piper Wheel (Sons of Calydon)",
        "palette": ["#D86432", "#C4CBD6"],
        "plate_groups": [
            ("main", "Calydon Rust-Orange Heroes & Goggles", "#D86432", 1),
            ("accent", "Brushed Chrome Buckles & Hardware", "#C4CBD6", 2),
        ],
        "notes": (
            "Sons of Calydon Steeltusk mechanic kit featuring curved retro teardrop-aviator open-lens "
            "trucker goggles (`IPD = 64.0 mm`, raycast-verified `2/2` open lenses `0%` plugged), winged-wheel "
            "Steeltusk trucker cap badge, dual chrome diesel exhaust-pipe belt buckle, and curved riveted wrist cuff."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_Retro_Trucker_Goggles_IPD64", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Trucker Cap / Eyewear (IPD 64 mm)", "mount": "2x Hidden Underside Elastic Strap Bridges (2/2 Open Lenses)", "plate_group": "main", "builder": c028_h01_curved_retro_trucker_goggles},
            {"id": "H02", "slug": "Steeltusk_WingedWheel_Cap_Badge", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Trucker Cap Front Crest", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": c028_h02_steeltusk_winged_wheel_cap_badge},
            {"id": "H03", "slug": "Chrome_ExhaustPipe_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "zone": "Waist / Mechanic Overalls Belt", "mount": "Twin Rear Ø8x2mm Magnet Pockets + Twin Stitch Tunnels", "plate_group": "accent", "builder": c028_h03_chrome_exhaust_pipe_belt_buckle},
            {"id": "H04", "slug": "Curved_Riveted_Mechanic_Wrist_Cuff", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists / Mechanic Cuff Pair", "mount": "2x Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c028_h04_curved_riveted_mechanic_wrist_cuff},
            {"id": "P01", "slug": "Overalls_Brass_Suspender_Buckle", "qty": 2, "zone": "Overalls Bib Straps", "mount": "Dual Pierced 30mm Webbing Slots", "plate_group": "accent", "builder": c028_p01_overalls_brass_suspender_buckle},
            {"id": "P02", "slug": "Steeltusk_LugNut_Hex_Stud", "qty": 6, "zone": "Jacket & Overalls Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c028_p02_steeltusk_lugnut_hex_stud},
            {"id": "P03", "slug": "Trucker_Cap_Side_Rivet_Pin", "qty": 2, "zone": "Trucker Cap Side Panels", "mount": "Rear Ø6x2mm Magnet Pocket", "plate_group": "main", "builder": c028_p03_trucker_cap_side_rivet_pin},
            {"id": "P04", "slug": "Mechanic_Keychain_Wrench_Fob", "qty": 1, "zone": "Hip Belt Loop Keychain", "mount": "Integral Jump-Ring Eyelet", "plate_group": "accent", "builder": c028_p04_mechanic_keychain_wrench_fob},
            {"id": "P05", "slug": "Steeltusk_Jacket_Gear_Emblem", "qty": 2, "zone": "Jacket Shoulder Patch Pair", "mount": "Rear Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c028_p05_steeltusk_jacket_gear_emblem},
        ],
        "flagged": [],
    },
    {
        "code": "C029",
        "slug": "Pulchra_Fellini",
        "name": "Pulchra Fellini (Sons of Calydon)",
        "palette": ["#32363E", "#E09A3E"],
        "plate_groups": [
            ("main", "Mercenary Charcoal Mask & Armor", "#32363E", 1),
            ("accent", "Amber Gold Revolver Buckle & Claws", "#E09A3E", 2),
        ],
        "notes": (
            "Mercenary Sons of Calydon feline hardware suite: mannequin-contoured sleek feline lower-face "
            "tactical mask (`H01a` Rigged + `H01b` Clean, exact `+2` genus lock, `0.0000 mm` front poke, "
            "`0.00 mm²` eye intrusion), notched cross-claw chest clasp, 6-chamber pierced revolver cylinder "
            "belt buckle, and angular curved mercenary forearm armor plates."
        ),
        "parts": [
            {"id": "H01a", "slug": "Curved_Feline_LowerFace_Mask_Rigged", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Lower Face / Feline Tactical Mask", "mount": "2x Hidden Underside Temple Elastic Bridges (Exact +2 Genus Lock)", "plate_group": "main", "expected_n_bridges": 2, "builder": lambda: c029_h01_feline_lower_face_mask(with_rig=True)},
            {"id": "H01b", "slug": "Curved_Feline_LowerFace_Mask_Clean", "qty": 1, "hero": True, "curved": True, "symmetric": True, "optional_clean": True, "needs_supports": True, "zone": "Lower Face / Feline Mask (Clean Shell)", "mount": "Optional Clean Smooth Back (DIY Foam/Strap Mount)", "plate_group": "main", "builder": lambda: c029_h01_feline_lower_face_mask(with_rig=False)},
            {"id": "H02", "slug": "Notched_CrossClaw_Chest_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Tactical Crop Harness", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": c029_h02_notched_crossclaw_chest_clasp},
            {"id": "H03", "slug": "Revolver_Cylinder_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist / Holster Utility Belt", "mount": "Rear Ø8x2mm Magnet Pocket + Twin Pierced Belt Slots", "plate_group": "accent", "builder": c029_h03_revolver_cylinder_belt_buckle},
            {"id": "H04", "slug": "Curved_Mercenary_Forearm_Plate", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Forearms / Armored Vambrace Pair", "mount": "2x Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c029_h04_curved_mercenary_forearm_plate},
            {"id": "P01", "slug": "Holster_QuickRelease_Clip", "qty": 2, "zone": "Thigh Holster Webbing", "mount": "Dual Pierced 20mm Webbing Slots", "plate_group": "main", "builder": c029_p01_holster_quickrelease_clip},
            {"id": "P02", "slug": "Feline_Claw_Collar_Tip", "qty": 2, "zone": "Jacket Collar Points", "mount": "Rear Ø6x2mm Magnet Pocket", "plate_group": "accent", "builder": c029_p02_feline_claw_collar_tip},
            {"id": "P03", "slug": "Ammo_Belt_Shell_Cap_Stud", "qty": 6, "zone": "Holster Utility Belt Studs", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c029_p03_ammo_belt_shell_cap_stud},
            {"id": "P04", "slug": "Mercenary_Strap_DRing_Loop", "qty": 4, "zone": "Harness Strap Keepers", "mount": "Pierced Tactical D-Ring Loop", "plate_group": "main", "builder": c029_p04_mercenary_strap_dring_loop},
        ],
        "flagged": [
            {"name": "Sculpted Feline Ears Pair", "print_qty": 2, "ref_file": "w10_pulchra_fellini_agent_pulchra_fellini_portrait.jpg", "crop_frac": (0.38, 0.01, 0.70, 0.24), "reason": "Organic lynx/feline ears with fur tufts — best crafted in faux fur or manual sculpt (0 Tripo)."},
            {"name": "Fluffy Feline Tail", "print_qty": 1, "ref_file": "w10_pulchra_fellini_agent_pulchra_fellini_portrait.jpg", "crop_frac": (0.04, 0.34, 0.62, 0.80), "reason": "Oversized plush/furry feline tail — soft-goods faux-fur build rather than rigid FDM."},
        ],
    },
    {
        "code": "C030",
        "slug": "Soldier_0_Anby",
        "name": "Soldier 0 - Anby (Silver Squad)",
        "palette": ["#E4E9F2", "#D8B356"],
        "plate_groups": [
            ("main", "Silver-White Ceramic Heroes & Headphones", "#E4E9F2", 1),
            ("accent", "Silver Squad Gold Emblems & Clips", "#D8B356", 2),
        ],
        "notes": (
            "Silver Squad combat accessory kit for Soldier 0 - Anby: winged lightning-bolt hollow acoustic "
            "headphone ear-cup pair, twin-blade Silver Squad chest emblem with '0' crest, delta-triangle "
            "speed-harness QR buckle, and slotted curved ceramic wrist blade-guards."
        ),
        "parts": [
            {"id": "H01", "slug": "Curved_Winged_Lightning_Headphone_Cup", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Head / Acoustic Ear-Cup Pair", "mount": "2x Hidden Underside Headband/Wig-Clip Bridges", "plate_group": "main", "builder": c030_h01_curved_winged_lightning_headphone_cup},
            {"id": "H02", "slug": "SilverSquad_TwinBlade_Chest_Emblem", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Chest / Silver Squad Insignia", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": c030_h02_silversquad_twinblade_chest_emblem},
            {"id": "H03", "slug": "Triangular_SpeedHarness_QR_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist / Speed-Harness Center", "mount": "Rear Ø8x2mm Magnet Pocket + 3x Pierced Harness Slots", "plate_group": "main", "builder": c030_h03_triangular_speedharness_qr_buckle},
            {"id": "H04", "slug": "Curved_Slotted_Wrist_BladeGuard", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Wrists / Slotted Blade-Guard Pair", "mount": "2x Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c030_h04_curved_slotted_wrist_bladeguard},
            {"id": "P01", "slug": "SilverSquad_Zero_Collar_Pin", "qty": 2, "zone": "Collar Rank Points", "mount": "Rear Ø6x2mm Magnet Pocket", "plate_group": "accent", "builder": c030_p01_silversquad_zero_collar_pin},
            {"id": "P02", "slug": "Lightning_Wing_Hair_Clip", "qty": 2, "zone": "Side Hair Accent Clips", "mount": "Flush Z=0 MW_66 Hair-Clip Rear Tunnel", "plate_group": "accent", "builder": c030_p02_lightning_wing_hair_clip},
            {"id": "P03", "slug": "SpeedHarness_Cord_Toggle", "qty": 4, "zone": "Combat Harness Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c030_p03_speedharness_cord_toggle},
            {"id": "P04", "slug": "SilverSquad_Boot_Ankle_Clasp", "qty": 2, "zone": "Combat Boot Ankle Straps", "mount": "Dual Pierced 16mm Webbing Slots", "plate_group": "main", "builder": c030_p04_silversquad_boot_ankle_clasp},
        ],
        "flagged": [],
    },
    {
        "code": "C031",
        "slug": "Yixuan",
        "name": "Yixuan (Yunkui Summit)",
        "palette": ["#E6B638", "#23252C"],
        "plate_groups": [
            ("main", "Imperial Yunkui Gold Heroes & Hairpin", "#E6B638", 1),
            ("accent", "Obsidian Ink Hardware & Buttons", "#23252C", 2),
        ],
        "notes": (
            "Yunkui Summit Grandmaster taoist accessory kit: octagonal Bagua / yin-yang taoist hairpin crest "
            "with all 8 sculpted trigrams, gilded Ruyi ink-cloud jade collar lock, pierced grandmaster "
            "octagonal twin-tassel obi medallion, and curved cloud-scroll sleeve cuffs."
        ),
        "parts": [
            {"id": "H01", "slug": "Octagonal_Bagua_Taoist_Hairpin_Crest", "qty": 1, "hero": True, "curved": False, "zone": "Hair / Grandmaster Taoist Hairpin", "mount": "Flush Z=0 MW_66 Hair-Clip Rear Tunnel + Prong Shaft", "plate_group": "main", "builder": c031_h01_octagonal_bagua_taoist_hairpin_crest},
            {"id": "H02", "slug": "Gilded_InkCloud_Jade_Collar_Lock", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Collar / Ruyi Cloud Jade Lock", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket + 3x Tassel Eyelets", "plate_group": "main", "builder": c031_h02_gilded_inkcloud_jade_collar_lock},
            {"id": "H03", "slug": "Grandmaster_Octagonal_Obi_Medallion", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist / Obi Sash Centerpiece", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket + Twin Tassel Eyelets", "plate_group": "main", "builder": c031_h03_grandmaster_octagonal_obi_medallion},
            {"id": "H04", "slug": "Curved_CloudScroll_Sleeve_Cuff", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Wrists / Sleeve Cuff Pair", "mount": "2x Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c031_h04_curved_cloudscroll_sleeve_cuff},
            {"id": "P01", "slug": "Yunkui_Tassel_Bell_Cap", "qty": 4, "zone": "Waist & Collar Silk Tassels", "mount": "Integral Top Jump-Ring Eyelet", "plate_group": "main", "builder": c031_p01_yunkui_tassel_bell_cap},
            {"id": "P02", "slug": "Bagua_Trigram_Coat_Button", "qty": 6, "zone": "Taoist Robe Lapel Buttons", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c031_p02_bagua_trigram_coat_button},
            {"id": "P03", "slug": "InkCloud_Ribbon_End_Finial", "qty": 4, "zone": "Robe Sash Ribbon Weights", "mount": "Integral Top Jump-Ring Eyelet", "plate_group": "accent", "builder": c031_p03_inkcloud_ribbon_end_finial},
            {"id": "P04", "slug": "Taoist_Sash_Slide_Keeper", "qty": 2, "zone": "Obi Sash Cord Keepers", "mount": "Dual Pierced 14mm Ribbon Slots", "plate_group": "accent", "builder": c031_p04_taoist_sash_slide_keeper},
        ],
        "flagged": [],
    },
    {
        "code": "C032",
        "slug": "Ju_Fufu",
        "name": "Ju Fufu (Yunkui Summit)",
        "palette": ["#E87E2E", "#F0C850"],
        "plate_groups": [
            ("main", "Fiery Tiger-Orange Heroes & Cauldron", "#E87E2E", 1),
            ("accent", "Summit Gold Bells & Frog Clasps", "#F0C850", 2),
        ],
        "notes": (
            "Yunkui Summit Disciple Ju Fufu martial-arts accessory suite: 4-toe geometric tiger-paw suzu bell "
            "hair-clasp pair, interlaced Chinese Pan-Chang braided knot lapel brooch, fiery Hu-Wei tripod "
            "Ding cauldron belt buckle, and lotus-scalloped curved martial-arts wrist bands."
        ),
        "parts": [
            {"id": "H01", "slug": "TigerPaw_Bell_HairClasp_Pair", "qty": 2, "hero": True, "curved": False, "symmetric": True, "zone": "Twin Hair Buns / Paw Bell Clasps", "mount": "Flush Z=0 MW_66 Hair-Clip Rear Tunnel + Tassel Bail", "plate_group": "accent", "builder": c032_h01_tigerpaw_bell_hairclasp_pair},
            {"id": "H02", "slug": "MartialArts_BraidedKnot_Lapel_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Mandarin Collar / Lapel Brooch", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket + Tassel Eyelet", "plate_group": "main", "builder": c032_h02_martialarts_braidedknot_lapel_brooch},
            {"id": "H03", "slug": "Fiery_HuWei_Cauldron_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist / Hu-Wei Sash Buckle", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c032_h03_fiery_huwei_cauldron_belt_buckle},
            {"id": "H04", "slug": "Curved_Scalloped_Martial_WristBand", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists / Martial-Arts Cuff Pair", "mount": "2x Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c032_h04_curved_scalloped_martial_wristband},
            {"id": "P01", "slug": "Mandarin_Frog_Clasp_Toggle", "qty": 4, "zone": "Martial Tunic Front Closures", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c032_p01_mandarin_frog_clasp_toggle},
            {"id": "P02", "slug": "Mini_Temple_Bell_Charm", "qty": 4, "zone": "Sash & Hair Tassel Drops", "mount": "Integral Top Jump-Ring Eyelet", "plate_group": "accent", "builder": c032_p02_mini_temple_bell_charm},
            {"id": "P03", "slug": "Flame_Scroll_Hair_Pin", "qty": 2, "zone": "Side Bangs Accent Hairpins", "mount": "Flush Z=0 MW_66 Hair-Clip Rear Tunnel", "plate_group": "main", "builder": c032_p03_flame_scroll_hair_pin},
            {"id": "P04", "slug": "Disciple_Sash_Ring_Buckle", "qty": 2, "zone": "Waist Sash Cord Rings", "mount": "Pierced 27mm Sash Ring", "plate_group": "accent", "builder": c032_p04_disciple_sash_ring_buckle},
        ],
        "flagged": [
            {"name": "Sculpted Tiger Ears Pair", "print_qty": 2, "ref_file": "w10_ju_fufu_agent_ju_fufu_portrait.jpg", "crop_frac": (0.14, 0.01, 0.62, 0.28), "reason": "Rounded furry tiger ears — soft-goods faux-fur or manual organic sculpt (0 Tripo)."},
            {"name": "Striped Fluffy Tiger Tail", "print_qty": 1, "ref_file": "w10_ju_fufu_agent_ju_fufu_portrait.jpg", "crop_frac": (0.44, 0.01, 0.86, 0.42), "reason": "Curved striped plush tiger tail — faux-fur soft-goods craft rather than rigid FDM."},
        ],
    },
    {
        "code": "C033",
        "slug": "Alice_Thymefield",
        "name": "Alice Thymefield (Spook Shack)",
        "palette": ["#D8B258", "#2B3856"],
        "plate_groups": [
            ("main", "Academy Brass-Gold Heroes & Filigree", "#D8B258", 1),
            ("accent", "Duelist Navy Hardware & Buttons", "#2B3856", 2),
        ],
        "notes": (
            "Spook Shack aristocratic academy duelist kit for Alice Thymefield: symmetrical bunny-crest "
            "diamond blazer brooch, asymmetric pleated-cape sunburst & sword-frog gilded clasp, pierced "
            "fencing-guard S-scroll filigree belt buckle, and tall scalloped Gothic academy wrist cuffs."
        ),
        "parts": [
            {"id": "H01", "slug": "BunnyCrest_Diamond_Blazer_Brooch", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Blazer Chest / Heraldic Brooch", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c033_h01_bunnycrest_diamond_blazer_brooch},
            {"id": "H02", "slug": "Asymmetric_PleatedCape_Gilded_Clasp", "qty": 1, "hero": True, "curved": False, "zone": "Shoulders / Pleated Cape Clasp", "mount": "Twin Rear Ø8x2mm Magnet Pockets", "plate_group": "main", "builder": c033_h02_asymmetric_pleatedcape_gilded_clasp},
            {"id": "H03", "slug": "FencingGuard_Filigree_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Waist / Academy Duelist Belt", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "main", "builder": c033_h03_fencingguard_filigree_belt_buckle},
            {"id": "H04", "slug": "Curved_Scalloped_Academy_Cuff", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists / Academy Cuff Pair", "mount": "2x Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c033_h04_curved_scalloped_academy_cuff},
            {"id": "P01", "slug": "Academy_Crest_Blazer_Button", "qty": 6, "zone": "Double-Breasted Blazer Buttons", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "main", "builder": c033_p01_academy_crest_blazer_button},
            {"id": "P02", "slug": "Duelist_Collar_Sword_Tip", "qty": 2, "zone": "Blazer Collar Points", "mount": "Rear Ø6x2mm Magnet Pocket", "plate_group": "accent", "builder": c033_p02_duelist_collar_sword_tip},
            {"id": "P03", "slug": "Pleated_Skirt_Chain_Clip", "qty": 2, "zone": "Skirt Waist Chain Anchors", "mount": "Rear Ø6x2mm Magnet Pocket + Top Eyelet", "plate_group": "accent", "builder": c033_p03_pleated_skirt_chain_clip},
            {"id": "P04", "slug": "Academy_Loafer_Buckle", "qty": 2, "zone": "Academy Shoes / Loafers", "mount": "Pierced 14mm Shoe Strap Frame", "plate_group": "main", "builder": c033_p04_academy_loafer_buckle},
        ],
        "flagged": [
            {"name": "Tall Sculpted Rabbit Ears", "print_qty": 2, "ref_file": "w12_alice_thymefield_agent_alice_thymefield_in_game_cit.jpg", "crop_frac": (0.26, 0.01, 0.74, 0.28), "reason": "Tall slender plush/furry lop-tip rabbit ears — soft-goods faux-fur or manual sculpt (0 Tripo)."},
        ],
    },
    {
        "code": "C034",
        "slug": "Ukinami_Yuzuha",
        "name": "Ukinami Yuzuha (Spook Shack)",
        "palette": ["#C83A44", "#E6C268"],
        "plate_groups": [
            ("main", "Shrine Vermilion Heroes & Ribbon Clasp", "#C83A44", 1),
            ("accent", "Festival Gold Bells & Charms", "#E6C268", 2),
        ],
        "notes": (
            "Spook Shack folklore hardware kit for Ukinami Yuzuha: wide pleated checkered hair-ribbon & "
            "tanuki suzu bell centerpiece clasp, ribbed Japanese chochin lantern-spirit lapel pin, twin-cord "
            "Japanese sailor-collar Y-knot buckle, and scalloped curved wrist charm cuffs."
        ),
        "parts": [
            {"id": "H01", "slug": "TanukiBell_Ribbon_Centerpiece_Clasp", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Hair / Checkered Ribbon Centerpiece", "mount": "Flush Z=0 MW_66 Hair-Clip Rear Tunnel + Bell Drops", "plate_group": "main", "builder": c034_h01_tanukibell_ribbon_centerpiece_clasp},
            {"id": "H02", "slug": "LanternSpirit_Lapel_Pin", "qty": 1, "hero": True, "curved": False, "zone": "Cardigan / Chochin Spirit Pin", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket + Arching Pole", "plate_group": "main", "builder": c034_h02_lantern_spirit_lapel_pin},
            {"id": "H03", "slug": "SailorCollar_TwinCord_Knot_Buckle", "qty": 1, "hero": True, "curved": False, "symmetric": True, "zone": "Collar / Sailor Tie-Knot Center", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket", "plate_group": "accent", "builder": c034_h03_sailorcollar_twincord_knot_buckle},
            {"id": "H04", "slug": "Curved_Scalloped_Wrist_Charm_Cuff", "qty": 2, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Wrists / Scalloped Charm Cuff Pair", "mount": "2x Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c034_h04_curved_scalloped_wrist_charm_cuff},
            {"id": "P01", "slug": "Checkered_Cardigan_Button", "qty": 5, "zone": "Cardigan Front Buttons", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "main", "builder": c034_p01_checkered_cardigan_button},
            {"id": "P02", "slug": "Tanuki_Leaf_Hair_Clip", "qty": 2, "zone": "Side Hair Foliage Clips", "mount": "Flush Z=0 MW_66 Hair-Clip Rear Tunnel", "plate_group": "accent", "builder": c034_p02_tanuki_leaf_hair_clip},
            {"id": "P03", "slug": "Shrine_Suzu_Bell_Drop", "qty": 4, "zone": "Ribbon & Bag Bell Drops", "mount": "Integral Top Jump-Ring Eyelet", "plate_group": "accent", "builder": c034_p03_shrine_suzu_bell_drop},
            {"id": "P04", "slug": "SpookShack_Bag_Charm_Tag", "qty": 1, "zone": "Satchel / Ema Charm Tag", "mount": "Integral Top Jump-Ring Eyelet", "plate_group": "accent", "builder": c034_p04_spookshack_bag_charm_tag},
        ],
        "flagged": [
            {"name": "Companion Tanuki Kama", "print_qty": 1, "ref_file": "w10_ukinami_yuzuha_agent_ukinami_yuzuha_portrait.jpg", "crop_frac": (0.02, 0.22, 0.48, 0.56), "reason": "Full organic animal shoulder companion Kama — requires dedicated plush or manual creature sculpt (0 Tripo)."},
        ],
    },
    {
        "code": "C035",
        "slug": "Anton_Ivanov_Ben_Bigger",
        "name": "Anton Ivanov & Ben Bigger (Belobog)",
        "palette": ["#E06424", "#7C848E"],
        "plate_groups": [
            ("main", "Belobog Safety-Orange Heroes & Drill", "#E06424", 1),
            ("accent", "Forged Cast-Steel Collar & Hardware", "#7C848E", 2),
        ],
        "notes": (
            "Belobog Heavy Industries bro-duo accessory pack for Anton Ivanov & Ben Bigger: Anton's spiral "
            "auger drill-bit bandana forehead crest and structural I-beam industrial rivet belt buckle, plus "
            "Ben's forged steel hazard-stripe accountant ledger badge and curved boiler-riveted collar plate."
        ),
        "parts": [
            {"id": "H01", "slug": "Anton_Spiral_DrillBit_Bandana_Crest", "qty": 1, "hero": True, "curved": False, "zone": "Anton Forehead / Bandana Crest", "mount": "Twin Rear Ø8x2mm Magnet Pockets + Twin Stitch Tunnels", "plate_group": "main", "builder": c035_h01_anton_spiral_drillbit_bandana_crest},
            {"id": "H02", "slug": "Anton_Industrial_Rivet_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "zone": "Anton Waist / Heavy Belt Buckle", "mount": "Twin Rear Ø8x2mm Magnet Pockets + Twin Stitch Tunnels", "plate_group": "main", "builder": c035_h02_anton_industrial_rivet_belt_buckle},
            {"id": "H03", "slug": "Ben_HazardStripe_Steel_Ledger_Badge", "qty": 1, "hero": True, "curved": False, "zone": "Ben Chest / Belobog Ledger Badge", "mount": "Rear Brooch Pin Bay + Ø8x2mm Magnet Pocket + Top Ring", "plate_group": "accent", "builder": c035_h03_ben_hazardstripe_steel_ledger_badge},
            {"id": "H04", "slug": "Curved_Ben_Belobog_Collar_Plate", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Ben Neck / Heavy Work-Coat Collar", "mount": "2x Hidden Underside Elastic Strap Bridges", "plate_group": "accent", "builder": c035_h04_curved_ben_belobog_collar_plate},
            {"id": "P01", "slug": "Belobog_Boiler_Rivet_Stud", "qty": 8, "zone": "Work Coat & Harness Trim", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "accent", "builder": c035_p01_belobog_boiler_rivet_stud},
            {"id": "P02", "slug": "Heavy_WorkCoat_D_Shackle", "qty": 4, "zone": "Belt & Shoulder Rigging Loops", "mount": "Pierced Industrial Clevis Ring", "plate_group": "accent", "builder": c035_p02_heavy_workcoat_d_shackle},
            {"id": "P03", "slug": "Anton_Bicep_Strap_Buckle", "qty": 2, "zone": "Anton Bicep & Wrist Straps", "mount": "Dual Pierced 20mm Webbing Slots", "plate_group": "main", "builder": c035_p03_anton_bicep_strap_buckle},
            {"id": "P04", "slug": "Ben_Ledger_Chain_Link", "qty": 4, "zone": "Ben Coat & Pocket Chain Links", "mount": "Pierced Welded Chain Link", "plate_group": "accent", "builder": c035_p04_ben_ledger_chain_link},
        ],
        "flagged": [],
    },
    {
        "code": "C036",
        "slug": "Nekomata_Nekomiya_Mana",
        "name": "Nekomata (Nekomiya Mana) (Cunning Hares)",
        "palette": ["#D83834", "#F2BE36"],
        "plate_groups": [
            ("main", "Cunning Hares Red Heroes & Kunai Buckle", "#D83834", 1),
            ("accent", "Cyber Yellow Choker Bell & Clips", "#F2BE36", 2),
        ],
        "notes": (
            "Cunning Hares street-acrobat cyber-neko kit for Nekomata (Nekomiya Mana): notched triangular "
            "barcode cyber-cat hair-clips, curved choker collar medallion with prominent sculpted suzu cat bell, "
            "jagged dual-ring kunai-sheath belt buckle, and notched dual-strap curved wrist guards."
        ),
        "parts": [
            {"id": "H01", "slug": "CyberCat_Barcode_Triangular_HairClip", "qty": 2, "hero": True, "curved": False, "zone": "Hair / Cyber-Cat Barcode Clips", "mount": "Flush Z=0 MW_66 Hair-Clip Rear Tunnel", "plate_group": "main", "builder": c036_h01_cybercat_barcode_triangular_hairclip},
            {"id": "H02", "slug": "Curved_CollarBell_Choker_Medallion", "qty": 1, "hero": True, "curved": True, "symmetric": True, "needs_supports": True, "zone": "Neck / Cyber-Neko Choker Collar", "mount": "2x Hidden Underside Choker Elastic Bridges", "plate_group": "accent", "builder": c036_h02_curved_collarbell_choker_medallion},
            {"id": "H03", "slug": "Jagged_KunaiSheath_Belt_Buckle", "qty": 1, "hero": True, "curved": False, "zone": "Waist / Kunai-Sheath Belt Buckle", "mount": "Twin Rear Ø8x2mm Magnet Pockets + Twin Kunai Rings", "plate_group": "main", "builder": c036_h03_jagged_kunaisheath_belt_buckle},
            {"id": "H04", "slug": "Curved_StreetAcrobat_DualStrap_WristGuard", "qty": 2, "hero": True, "curved": True, "needs_supports": True, "zone": "Wrists / Dual-Strap Acrobat Guards", "mount": "2x Hidden Underside Elastic Strap Bridges", "plate_group": "main", "builder": c036_h04_curved_streetacrobat_dualstrap_wristguard},
            {"id": "P01", "slug": "CunningHares_CatFace_Pin", "qty": 2, "zone": "Jacket & Shorts Lapel Pin", "mount": "Rear Ø6x2mm Magnet Pocket", "plate_group": "accent", "builder": c036_p01_cunninghares_catface_pin},
            {"id": "P02", "slug": "Kunai_Ring_Zip_Pull", "qty": 4, "zone": "Streetwear Zippers & Pouches", "mount": "Pierced Kunai Pommel Ring", "plate_group": "accent", "builder": c036_p02_kunai_ring_zip_pull},
            {"id": "P03", "slug": "Street_Shorts_Tab_Buckle", "qty": 2, "zone": "Streetwear Shorts Waist Straps", "mount": "Dual Pierced 16mm Webbing Slots", "plate_group": "main", "builder": c036_p03_street_shorts_tab_buckle},
            {"id": "P04", "slug": "Barcode_Tag_Ankle_Clip", "qty": 2, "zone": "Leg Straps & Sneakers", "mount": "Flush Z=0 Recessed Stitch Tunnel", "plate_group": "main", "builder": c036_p04_barcode_tag_ankle_clip},
        ],
        "flagged": [
            {"name": "Sculpted Cat Ears Pair", "print_qty": 2, "ref_file": "w10_nekomata_nekomiya_mana_agent_nekomiya_mana_portrait.jpg", "crop_frac": (0.20, 0.01, 0.76, 0.28), "reason": "Organic furry cat ears — soft-goods faux-fur headband or manual organic sculpt (0 Tripo)."},
            {"name": "Twin Mechanical Cat Tails", "print_qty": 2, "ref_file": "w10_nekomata_nekomiya_mana_agent_nekomiya_mana_portrait.jpg", "crop_frac": (0.01, 0.22, 0.44, 0.72), "reason": "Long multi-jointed cyber-mechanical forked tails exceed rigid garment accessory scope."},
        ],
    },
]


# ===========================================================================
# CANONICAL REFERENCE QUERIES & STRICT GATE-5B REFERENCE HYGIENE (`C027`–`C036`)
# ===========================================================================
def get_ref_queries() -> list[CharacterRefQuery]:
    return [
        CharacterRefQuery(
            code="C027", slug="Von_Lycaon", name="Von Lycaon (Victoria Housekeeping Co.)",
            search_terms=["von lycaon", "lycaon"],
            wiki_titles=["File:Agent Von Lycaon Portrait.png", "File:Von Lycaon Character Sheet.png", "File:Agent Von Lycaon In-Game.png", "File:Agent Von Lycaon In-Game City.png"],
        ),
        CharacterRefQuery(
            code="C028", slug="Piper_Wheel", name="Piper Wheel (Sons of Calydon)",
            search_terms=["piper wheel", "piper"],
            wiki_titles=["File:Agent Piper Wheel Portrait.png", "File:Agent Piper Wheel In-Game.png", "File:Agent Piper Wheel In-Game City.png"],
        ),
        CharacterRefQuery(
            code="C029", slug="Pulchra_Fellini", name="Pulchra Fellini (Sons of Calydon)",
            search_terms=["pulchra fellini", "pulchra"],
            wiki_titles=["File:Agent Pulchra Fellini Portrait.png", "File:Pulchra Fellini Character Sheet.png", "File:Agent Pulchra Fellini In-Game.png", "File:Agent Pulchra Fellini In-Game City.png"],
        ),
        CharacterRefQuery(
            code="C030", slug="Soldier_0_Anby", name="Soldier 0 - Anby (Silver Squad)",
            search_terms=["soldier 0 anby", "silver soldier anby", "sanby"],
            extra_deny=["cunning hares", "demara"],
            wiki_titles=["File:Agent Soldier 0 - Anby Portrait.png", "File:Agent Soldier 0 - Anby In-Game.png", "File:Agent Soldier 0 - Anby In-Game City.png"],
        ),
        CharacterRefQuery(
            code="C031", slug="Yixuan", name="Yixuan (Yunkui Summit)",
            search_terms=["yixuan", "yi xuan"],
            extra_deny=["trails of ink", "ink skin", "skin", "alternative"],
            wiki_titles=["File:Agent Yixuan Portrait.png", "File:Agent Yixuan In-Game.png", "File:Agent Yixuan In-Game City.png"],
        ),
        CharacterRefQuery(
            code="C032", slug="Ju_Fufu", name="Ju Fufu (Yunkui Summit)",
            search_terms=["ju fufu", "jufufu"],
            wiki_titles=["File:Agent Ju Fufu Portrait.png", "File:Agent Ju Fufu In-Game.png", "File:Agent Ju Fufu In-Game City.png"],
        ),
        CharacterRefQuery(
            code="C033", slug="Alice_Thymefield", name="Alice Thymefield (Spook Shack)",
            search_terms=["alice thymefield"],
            extra_deny=["thyme", "sea", "skin", "holiday", "ocean"],
            wiki_titles=["File:Agent Alice Thymefield Portrait.png", "File:Agent Alice Thymefield In-Game.png", "File:Agent Alice Thymefield In-Game City.png"],
        ),
        CharacterRefQuery(
            code="C034", slug="Ukinami_Yuzuha", name="Ukinami Yuzuha (Spook Shack)",
            search_terms=["ukinami yuzuha", "yuzuha"],
            extra_deny=["tanuki in broad daylight", "skin", "holiday", "ocean"],
            wiki_titles=["File:Agent Ukinami Yuzuha Portrait.png", "File:Agent Ukinami Yuzuha In-Game.png", "File:Agent Ukinami Yuzuha In-Game City.png"],
        ),
        CharacterRefQuery(
            code="C035", slug="Anton_Ivanov_Ben_Bigger", name="Anton Ivanov & Ben Bigger (Belobog Heavy Industries)",
            search_terms=["anton ivanov", "ben bigger"],
            wiki_titles=[
                "File:Agent Anton Ivanov Portrait.png", "File:Anton Ivanov Character Sheet.png",
                "File:Agent Ben Bigger Portrait.png", "File:Ben Bigger Character Sheet.png",
                "File:Agent Anton Ivanov In-Game.png", "File:Agent Ben Bigger In-Game.png",
            ],
        ),
        CharacterRefQuery(
            code="C036", slug="Nekomata_Nekomiya_Mana", name="Nekomata (Nekomiya Mana) (Cunning Hares)",
            search_terms=["nekomata", "nekomiya mana"],
            extra_deny=["mcdonalds", "kfc", "collab", "cafe", "lawson", "familymart"],
            wiki_titles=["File:Agent Nekomiya Mana Portrait.png", "File:Nekomiya Mana Character Sheet.png", "File:Agent Nekomiya Mana In-Game.png", "File:Agent Nekomiya Mana In-Game City.png"],
        ),
    ]


EXPLICIT_REF_REMOVE: dict[str, set[str]] = {
    "C027": {
        "01_von_lycaon_dokidoki_std_gallery.jpg",
        "02_von_lycaon_dokidoki_std_gallery.jpg",
        "03_von_lycaon_dokidoki_std_gallery.jpg",
    },
    "C028": {
        "01_piper_wheel_wiki_wiki_Agent_Piper_Wheel_Portra.jpg",
        "02_piper_wheel_wiki_wiki_Agent_Piper_Wheel_In-Gam.jpg",
        "03_piper_wheel_wiki_wiki_Agent_Piper_Wheel_In-Gam.jpg",
    },
    "C029": {
        "01_pulchra_fellini_wiki_wiki_Agent_Pulchra_Fellini_Po.jpg",
        "02_pulchra_fellini_wiki_wiki_Pulchra_Fellini_Characte.jpg",
        "03_pulchra_fellini_wiki_wiki_Agent_Pulchra_Fellini_In.jpg",
        "04_pulchra_fellini_wiki_wiki_Agent_Pulchra_Fellini_In.jpg",
    },
    "C030": {
        "01_soldier_0_anby_wiki_wiki_Agent_Soldier_0_-_Anby_P.jpg",
        "02_soldier_0_anby_wiki_wiki_Agent_Soldier_0_-_Anby_I.jpg",
        "03_soldier_0_anby_wiki_wiki_Agent_Soldier_0_-_Anby_I.jpg",
    },
    "C031": {"04_yixuan_dokidoki_r_flatlay.jpg"},
    "C032": {
        "01_ju_fufu_wiki_wiki_Agent_Ju_Fufu_Portrait.jpg",
        "02_ju_fufu_wiki_wiki_Agent_Ju_Fufu_In-Game.jpg",
        "03_ju_fufu_wiki_wiki_Agent_Ju_Fufu_In-Game_Ci.jpg",
    },
    "C033": {"04_alice_thymefield_dokidoki_r_flatlay.jpg"},
    "C034": {"04_ukinami_yuzuha_dokidoki_sr_flatlay.jpg"},
    "C035": {
        "01_anton_ivanov_ben_bigger_wiki_wiki_Agent_Anton_Ivanov_Portr.jpg",
        "03_anton_ivanov_ben_bigger_wiki_wiki_Agent_Ben_Bigger_Portrai.jpg",
    },
    "C036": {
        "01_nekomata_nekomiya_mana_dokidoki_r_gallery.jpg",
        "02_nekomata_nekomiya_mana_dokidoki_r_gallery.jpg",
        "03_nekomata_nekomiya_mana_dokidoki_r_gallery.jpg",
        "04_nekomata_nekomiya_mana_dokidoki_r_flatlay.jpg",
    },
}


def _flatten_alpha_clean_jpg(raw_bytes: bytes, bg_rgb: tuple[int, int, int] = (242, 244, 248)) -> tuple[bytes, int, int]:
    """Composite transparent PNG/WebP onto crisp #F2F4F8 studio background -> clean RGB JPEG (0 alpha glitch stripes)."""
    im = Image.open(io.BytesIO(raw_bytes))
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        rgba = im.convert("RGBA")
        bg = Image.new("RGB", rgba.size, bg_rgb)
        bg.paste(rgba, mask=rgba.split()[3])
        rgb = bg
    else:
        rgb = im.convert("RGB")
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=93, subsampling=0)
    return buf.getvalue(), rgb.width, rgb.height


def enforce_batch3_ref_hygiene(
    explicit_remove: dict[str, set[str]] | None = None,
    only_codes: set[str] | None = None,
) -> None:
    """Enforce Gate 5B strict reference hygiene across C027-C036 ONLY."""
    sroot = get_series_root(SERIES_CODE)
    merged_remove: dict[str, set[str]] = {k: set(v) for k, v in EXPLICIT_REF_REMOVE.items()}
    if explicit_remove:
        for k, v in explicit_remove.items():
            merged_remove.setdefault(k, set()).update(v)

    for q in get_ref_queries():
        if only_codes and q.code not in only_codes:
            continue
        folder = f"{q.code}_{q.slug}_Accessories"
        rdir = sroot / folder / "01_Reference_Photos"
        if not rdir.exists():
            continue

        sj = rdir / "reference_sources.json"
        meta = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else {
            "code": f"{SERIES_CODE}-{q.code}",
            "series_code": SERIES_CODE,
            "game": "Zenless Zone Zero",
            "character": q.name,
            "slug": q.slug,
            "allow_keywords": list(q.allow_keywords),
            "product_title": "",
            "product_url": "",
            "selected_products": [],
            "images": [],
        }
        if q.code in ("C027", "C036"):
            meta["product_title"] = ""
            meta["product_url"] = ""
            meta["selected_products"] = []
        img_meta_map = {im.get("file"): im for im in meta.get("images", []) if im.get("file")}
        bad_set = set(merged_remove.get(q.code, set()))

        for p in sorted(rdir.iterdir()):
            if not p.is_file() or p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
                continue
            remove_reason = None
            if p.name in bad_set or "_wiki_wiki_" in p.name:
                remove_reason = "explicit_prune"
            else:
                try:
                    with Image.open(p) as im:
                        w, h = im.size
                        ar_v = h / max(1, w)
                    if ar_v > 2.40:
                        remove_reason = f"tall_strip_aspect_{ar_v:.2f}"
                    elif min(w, h) < 280:
                        remove_reason = f"low_res_{w}x{h}"
                except Exception as exc:
                    remove_reason = f"corrupt_{exc}"
            if remove_reason:
                print(f"  [HYGIENE PRUNE] {q.code}/{p.name} ({remove_reason})", flush=True)
                p.unlink(missing_ok=True)
                img_meta_map.pop(p.name, None)

        existing_names = {p.name for p in rdir.iterdir() if p.is_file()}
        has_all_w = sum(1 for n in existing_names if n.startswith("w1")) >= len(q.wiki_titles)
        if not has_all_w:
            wiki_hits = fetch_wiki_canonical_images(
                ZZZ_WIKI_API,
                list(q.wiki_titles),
                max_images=len(q.wiki_titles),
                allow_keywords=q.allow_keywords,
            )
            slug_l = re.sub(r"[^a-z0-9]+", "_", q.slug.lower()).strip("_")
            existing_shas = {
                hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(rdir.iterdir())
                if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
            }
            next_idx = 10
            for fn, url in wiki_hits:
                res_img = _download_and_verify_image_ram(url)
                if res_img is None:
                    continue
                raw_data, _, _, _ = res_img
                clean_jpg, cw, ch = _flatten_alpha_clean_jpg(raw_data)
                sha = hashlib.sha256(clean_jpg).hexdigest()
                if sha in existing_shas:
                    continue
                stem = re.sub(r"[^a-z0-9]+", "_", Path(fn).stem.lower()).strip("_")[:34]
                out_name = f"w{next_idx:02d}_{slug_l}_{stem}.jpg"
                next_idx += 1
                (rdir / out_name).write_bytes(clean_jpg)
                existing_shas.add(sha)
                img_meta_map[out_name] = {
                    "file": out_name,
                    "source": "wiki",
                    "kind": f"wiki_{stem[:24]}",
                    "w": cw,
                    "h": ch,
                    "kb": round(len(clean_jpg) / 1024.0, 1),
                    "sha256": sha,
                    "url": url,
                }

        seen_f_sha: set[str] = set()
        kept_files: list[dict[str, Any]] = []
        for p in sorted(rdir.iterdir()):
            if not p.is_file() or p.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
                continue
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            if sha in seen_f_sha:
                p.unlink(missing_ok=True)
                continue
            seen_f_sha.add(sha)
            im_m = img_meta_map.get(p.name, {"file": p.name, "source": "verified"})
            im_m["file"] = p.name
            im_m["sha256"] = sha
            kept_files.append(im_m)

        meta["images"] = kept_files
        meta["fetched_at"] = datetime.datetime.now().isoformat(timespec="seconds")
        sj.write_text(json.dumps(meta, indent=2), encoding="utf-8")


# ===========================================================================
# DEEP CROSS-SERIES AUDIT (ALL 36 MW_103 AGENTS — EXACT 0.5 mm 0° & 90° IoU!)
# ===========================================================================
def _rasterize_xy_masks(tm: trimesh.Trimesh, res_mm: float = 0.5, half_span: float = 120.0) -> tuple[np.ndarray, np.ndarray]:
    """Rasterize mesh XY filled-triangle projection onto centered 0.5 mm grid -> (raw_mask, filled_mask)."""
    n_pix = int(round(2.0 * half_span / res_mm))
    verts = np.asarray(tm.vertices, dtype=np.float64)
    cxy = 0.5 * (verts[:, :2].min(axis=0) + verts[:, :2].max(axis=0))
    xy = verts[:, :2] - cxy
    px = np.round((xy[:, 0] + half_span) / res_mm).astype(np.int32)
    py = np.round((xy[:, 1] + half_span) / res_mm).astype(np.int32)
    img = Image.new("1", (n_pix, n_pix), 0)
    dr = ImageDraw.Draw(img)
    faces = np.asarray(tm.faces, dtype=np.int32)
    for f in faces:
        dr.polygon(
            [(int(px[f[0]]), int(py[f[0]])), (int(px[f[1]]), int(py[f[1]])), (int(px[f[2]]), int(py[f[2]]))],
            fill=1,
        )
    raw = np.asarray(img, dtype=bool)
    filled = ndimage.binary_fill_holes(raw)
    return raw, filled


def _raycast_open_lens_check(
    tm: trimesh.Trimesh,
    x_centers: tuple[float, float],
    y_center: float,
    probe_r: float = 8.5,
    step_mm: float = 0.7,
) -> dict[str, Any]:
    """Verify twin open eyewear lens apertures via 0.7 mm top-down Z-raycast (0% plugged = PASS)."""
    z_top = float(tm.bounds[1, 2]) + 20.0
    xs = np.arange(-probe_r, probe_r + 1e-6, step_mm)
    ys = np.arange(-probe_r, probe_r + 1e-6, step_mm)
    gx, gy = np.meshgrid(xs, ys)
    in_disk = (gx * gx + gy * gy) <= (probe_r * probe_r)
    ox_base, oy_base = gx[in_disk], gy[in_disk]
    intersector = tm.ray
    stats = {}
    for side, xc in zip(("L", "R"), x_centers):
        origins = np.column_stack([ox_base + xc, oy_base + y_center, np.full_like(ox_base, z_top)])
        dirs = np.tile(np.array([[0.0, 0.0, -1.0]]), (len(origins), 1))
        hit_idx = intersector.intersects_id(origins, dirs, return_locations=False)
        n_rays = len(origins)
        n_hits = int(len(np.unique(hit_idx))) if len(hit_idx) else 0
        plug_pct = 100.0 * n_hits / max(1, n_rays)
        stats[side] = {"rays": n_rays, "hits": n_hits, "plug_pct": plug_pct}
    return stats


def _raycast_front_poke_check(tm_rig: trimesh.Trimesh, tm_cln: trimesh.Trimesh, step_mm: float = 0.5) -> float:
    """Measure max exterior +Z bridge poke-through (Rigged vs Clean shell) via 0.5 mm top-down Z-raycast."""
    b = tm_cln.bounds
    xs = np.arange(b[0, 0] + 1.0, b[1, 0] - 1.0, step_mm)
    ys = np.arange(b[0, 1] + 1.0, b[1, 1] - 1.0, step_mm)
    gx, gy = np.meshgrid(xs, ys)
    z_top = float(max(tm_rig.bounds[1, 2], tm_cln.bounds[1, 2])) + 20.0
    origins = np.column_stack([gx.ravel(), gy.ravel(), np.full(gx.size, z_top)])
    dirs = np.tile(np.array([[0.0, 0.0, -1.0]]), (len(origins), 1))
    locs_r, idx_r, _ = tm_rig.ray.intersects_location(origins, dirs, multiple_hits=False)
    locs_c, idx_c, _ = tm_cln.ray.intersects_location(origins, dirs, multiple_hits=False)
    z_r = np.full(gx.size, -1e9)
    z_c = np.full(gx.size, -1e9)
    if len(idx_r):
        z_r[idx_r] = locs_r[:, 2]
    if len(idx_c):
        z_c[idx_c] = locs_c[:, 2]
    both = (z_r > -1e8) & (z_c > -1e8)
    if not np.any(both):
        return 0.0
    return float(max(0.0, float(np.max(z_r[both] - z_c[both]))))


def _check_eye_intrusion_mm2(
    tm: trimesh.Trimesh,
    mode: str,
    res_mm: float = 0.5,
) -> float:
    """
    Compute exact eye-aperture intrusion area (mm²) on Adult Head Mannequin IPD=64.0 mm coordinates:
      - `unilateral_right_eyepatch` (C027): optical center sits over right eye (X_head=+32 mm);
        checks intrusion into UNCOVERED left eye ellipse (center X_head=-32 mm, rx=18 mm, ry=10 mm).
      - `lower_face_mask` (C029): nose-bridge tip sits at Y_head=+36 mm (between eyes at Y_eye=+32 mm);
        checks intrusion into BOTH eye ellipses (center X_head=±32 mm, Y_eye=+32 mm, rx=18 mm, ry=10 mm).
    """
    verts = np.asarray(tm.vertices, dtype=np.float64)
    # Shift into anatomical head coordinates matching mask placement
    if mode == "unilateral_right_eyepatch":
        # Lens was built at X_local=-24 (centroid X=+5 -> offset -29 from centroid) -> shift X by +61.0 mm so lens sits at X_head=+32 mm!
        cxy = 0.5 * (verts[:, :2].min(axis=0) + verts[:, :2].max(axis=0))
        vx = (verts[:, 0] - cxy[0]) + 61.0
        vy = verts[:, 1] - cxy[1]
        eye_zones = [(-32.0, 0.0, 18.0, 10.0)]
    else:
        # C029 lower-face mask: symmetric X=0, nose peak sits at Y_max (~+36 mm), eyes sit at X=±32, Y=+32 mm
        cxy = 0.5 * (verts[:, :2].min(axis=0) + verts[:, :2].max(axis=0))
        # Preserve nose-peak alignment: nose tip is at Y_top; shift so Y_max = +36.0 mm
        y_shift = 36.0 - float(verts[:, 1].max())
        vx = verts[:, 0] - cxy[0]
        vy = verts[:, 1] + y_shift
        eye_zones = [(-32.0, 32.0, 18.0, 10.0), (32.0, 32.0, 18.0, 10.0)]

    half_span = 120.0
    n_pix = int(round(2.0 * half_span / res_mm))
    px = np.round((vx + half_span) / res_mm).astype(np.int32)
    py = np.round((vy + half_span) / res_mm).astype(np.int32)
    img = Image.new("1", (n_pix, n_pix), 0)
    dr = ImageDraw.Draw(img)
    for f in np.asarray(tm.faces, dtype=np.int32):
        dr.polygon([(int(px[f[0]]), int(py[f[0]])), (int(px[f[1]]), int(py[f[1]])), (int(px[f[2]]), int(py[f[2]]))], fill=1)
    mask_grid = np.asarray(img, dtype=bool)

    xs = (np.arange(n_pix) * res_mm) - half_span
    ys = (np.arange(n_pix) * res_mm) - half_span
    gx, gy = np.meshgrid(xs, ys)
    eye_grid = np.zeros_like(mask_grid)
    for (ex, ey, rx, ry) in eye_zones:
        eye_grid |= (((gx - ex) / rx) ** 2 + ((gy - ey) / ry) ** 2) <= 1.0

    intr_pix = int(np.count_nonzero(mask_grid & eye_grid))
    return float(intr_pix) * (res_mm * res_mm)


def run_full_mw103_36_agent_audit(require_renders: bool = True) -> None:
    """
    Run COMPLETE 36-Agent (`C001`–`C036`) Gate 5B Forensic Audit:
      1. `audit_character_pack()` 10/10 PASS on `C027`–`C036`.
      2. `audit_series_distinctness()` 0 duplicates across ALL 36 agents (`C001`–`C036`).
      3. Batch 3 Hero Richness (`tris >= 2,000`, `uniq_normals >= 600`, `tris/facet <= 10.0`) — ZERO flat padding!
      4. Functional Mask & Eyewear Ergonomics:
         - `C027` & `C029`: exact `+2` genus lock (`H01a` vs `H01b`), `0.0000 mm` front poke, `0.00 mm²` eye intrusion!
         - `C028`: raycast-verified `2/2` OPEN lenses (`0.0%` plugged) at `IPD = 64.0 mm`!
      5. `0` unflagged cross-character STL SHA-256 duplicates across ALL 36 agents!
      6. Exact `0.5 mm` filled-triangle XY silhouette IoU `< 0.72` checking BOTH `0°` AND `90°` rotated
         across ALL ~125 Heroes (flat + curved!) in ALL 36 agents (`C001`–`C036`) for every Batch-3-involved pair!
    """
    sroot = get_series_root(SERIES_CODE)
    b3_codes = {f"C{i:03d}" for i in range(27, 37)}
    print(f"\n{'='*100}\nRUNNING FULL 36-AGENT MW_103 FORENSIC AUDIT (C001-C036 | 0°+90° IoU<0.72 | Mask/Goggle | SHA | QA)\n{'='*100}")

    errors: list[str] = []

    # 1. Standard engine audit_character_pack() on all 10 Batch 3 agents
    qa_pass = 0
    for sp in ZZZ_B3_CHARACTER_SPECS:
        cdir = sroot / f"{sp['code']}_{sp['slug']}_Accessories"
        qa = audit_character_pack(cdir, series_root=sroot, require_renders=require_renders)
        if qa["passed"]:
            qa_pass += 1
        else:
            errors.extend([f"{sp['code']} QA: {e}" for e in qa["errors"]])
    print(f"[1] audit_character_pack (C027-C036): {qa_pass}/10 PASS (require_renders={require_renders})")

    # 2. Cross-series distinctness across ALL 36 agents
    dist = audit_series_distinctness(sroot)
    print(
        f"[2] audit_series_distinctness (C001-C036): passed={dist['passed']} | chars={dist['characters_scanned']} "
        f"| heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}"
    )
    if not dist["passed"]:
        errors.append(f"audit_series_distinctness FAILED: {dist['duplicates']}")

    # 3. Scan ALL 36 agents (C001-C036): SHA-256, Batch 3 richness, Mask/Goggle ergonomics, 0.5 mm XY masks
    all_heroes: list[dict[str, Any]] = []
    sha_map: dict[str, list[str]] = {}

    for cdir in sorted(sroot.glob("C*")):
        mp = cdir / "ACCESSORY_MANIFEST.json"
        if not mp.exists():
            continue
        man = json.loads(mp.read_text(encoding="utf-8"))
        code = str(man.get("code", cdir.name[:4]))
        stl_dir = cdir / "05_Final_STL_Under500k"
        genus_map: dict[str, int] = {}
        mesh_map: dict[str, trimesh.Trimesh] = {}

        for p in man.get("pieces", []):
            uid = str(p["id"])
            sp = stl_dir / p["file"]
            if not sp.exists():
                errors.append(f"Missing STL: {code} {uid} {p['file']}")
                continue

            raw_b = None
            for _att in range(4):
                try:
                    raw_b = sp.read_bytes()
                    break
                except OSError:
                    time.sleep(0.6)
            if raw_b is None:
                raw_b = sp.read_bytes()
            sha = hashlib.sha256(raw_b).hexdigest()
            is_shared = bool(p.get("shared_utility", False))
            is_hero = bool(p.get("mw99_bespoke_hero")) or uid.startswith("H")
            is_opt_clean = bool(p.get("optional_clean", False))

            if not is_shared:
                sha_map.setdefault(sha, []).append(f"{code}:{uid}:{p['file']}")

            tm = trimesh.load(io.BytesIO(raw_b), file_type="stl", force="mesh")
            mesh_map[uid] = tm
            dims = tm.bounds[1] - tm.bounds[0]
            tris = len(tm.faces)

            if code in b3_codes:
                uniq_n = int(len(np.unique(np.round(tm.face_normals, 2), axis=0)))
                n_fac = max(1, int(len(tm.facets)))
                tpf = float(tris) / float(n_fac)
                g_val, _ = _compute_mesh_genus_and_euler(tm)
                genus_map[uid] = g_val
                if is_hero:
                    ok_rich = (tris >= 2000) and (uniq_n >= 600) and (tpf <= 10.0)
                    tag = "OK" if ok_rich else "FAIL"
                    print(
                        f"  [HERO {tag:4s}] {code}-{uid:4s} {p['file'][:48]:48s} | "
                        f"{dims[0]:5.1f}x{dims[1]:5.1f}x{dims[2]:4.1f} | {tris:6,d} tris | uniq_n={uniq_n:5d} | t/f={tpf:4.2f} | g={g_val}"
                    )
                    if not ok_rich:
                        errors.append(f"Hero richness FAIL {code}-{uid}: tris={tris}, uniq_n={uniq_n}, t/f={tpf:.2f}")

            if is_hero and not is_shared and not is_opt_clean:
                raw_m, fill_m = _rasterize_xy_masks(tm, res_mm=0.5, half_span=120.0)
                all_heroes.append({
                    "code": code,
                    "uid": uid,
                    "file": p["file"],
                    "curved": bool(p.get("curved_mw99_style", False)),
                    "raw_0": raw_m,
                    "raw_90": np.rot90(raw_m),
                    "fill_0": fill_m,
                    "fill_90": np.rot90(fill_m),
                })

        # Ergonomic Mask Verification for C027 (Unilateral Eyepatch) & C029 (Lower-Face Feline Mask)
        if code in ("C027", "C029"):
            g_rig = genus_map.get("H01a")
            g_cln = genus_map.get("H01b")
            poke = _raycast_front_poke_check(mesh_map["H01a"], mesh_map["H01b"], step_mm=0.5)
            intr_mode = "unilateral_right_eyepatch" if code == "C027" else "lower_face_mask"
            eye_intr = _check_eye_intrusion_mm2(mesh_map["H01a"], mode=intr_mode, res_mm=0.5)
            print(
                f"  [MASK ERGO] {code}: genus(H01a)={g_rig}, genus(H01b)={g_cln} (delta={g_rig - g_cln:+d}) | "
                f"front_poke={poke:.4f} mm | eye_intrusion={eye_intr:.2f} mm²"
            )
            if g_rig is None or g_cln is None or g_rig != g_cln + 2 or poke > 0.001 or eye_intr > 0.0:
                errors.append(f"Mask ergonomics FAIL on {code}: g_rig={g_rig}, g_cln={g_cln}, poke={poke:.4f}, eye_intr={eye_intr:.2f}")

        # Open-Lens 0.7 mm Z-Raycast Verification for C028 Piper Wheel Retro Trucker Goggles (IPD=64 mm)
        if code == "C028" and "H01" in mesh_map:
            tm_gog = mesh_map["H01"]
            ymid = 0.5 * (tm_gog.bounds[0, 1] + tm_gog.bounds[1, 1]) - 3.5
            lstats = _raycast_open_lens_check(tm_gog, (-31.0, 31.0), ymid, probe_r=9.0, step_mm=0.7)
            print(
                f"  [OPEN LENS] C028-H01: L={lstats['L']['plug_pct']:.1f}% ({lstats['L']['hits']}/{lstats['L']['rays']}) | "
                f"R={lstats['R']['plug_pct']:.1f}% ({lstats['R']['hits']}/{lstats['R']['rays']}) @ IPD=64mm (y={ymid:.1f})"
            )
            if lstats["L"]["plug_pct"] > 0.0 or lstats["R"]["plug_pct"] > 0.0:
                errors.append(f"Open-lens FAIL on C028-H01: {lstats}")

    # 4. Unflagged cross-character STL SHA-256 duplicates across ALL 36 agents
    dup_shas = {k: v for k, v in sha_map.items() if len({x.split(":")[0] for x in v}) >= 2}
    print(f"[3] Unflagged cross-character STL SHA-256 duplicates across all 36 agents: {len(dup_shas)}")
    for k, v in dup_shas.items():
        errors.append(f"Cross-character STL SHA-256 duplicate {k[:12]}: {v}")

    # 5. ALL-PAIRS (36 agents, ~125 Heroes, Flat + Curved!) Exact 0.5 mm Filled-Triangle XY IoU (0° AND 90°!)
    worst_by_b3: dict[str, tuple[float, str, str]] = {}
    iou_collisions: list[str] = []
    n_h = len(all_heroes)
    for i in range(n_h):
        ei = all_heroes[i]
        id_i = f"{ei['code']}-{ei['uid']}"
        for j in range(i + 1, n_h):
            ej = all_heroes[j]
            if ei["code"] == ej["code"]:
                continue
            if ei["code"] not in b3_codes and ej["code"] not in b3_codes:
                continue
            id_j = f"{ej['code']}-{ej['uid']}"

            # Check BOTH 0° and 90° rotated filled-triangle XY silhouettes!
            i0 = int(np.count_nonzero(ei["raw_0"] & ej["raw_0"]))
            u0 = int(np.count_nonzero(ei["raw_0"] | ej["raw_0"]))
            iou_0 = i0 / max(1, u0)

            i90 = int(np.count_nonzero(ei["raw_0"] & ej["raw_90"]))
            u90 = int(np.count_nonzero(ei["raw_0"] | ej["raw_90"]))
            iou_90 = i90 / max(1, u90)

            if iou_90 >= iou_0:
                best_iou, orient = iou_90, "90°"
            else:
                best_iou, orient = iou_0, "0°"

            for a_id, a_code, b_id in ((id_i, ei["code"], id_j), (id_j, ej["code"], id_i)):
                if a_code in b3_codes:
                    prev = worst_by_b3.get(a_id)
                    if prev is None or best_iou > prev[0]:
                        worst_by_b3[a_id] = (best_iou, orient, b_id)

            if best_iou >= 0.72:
                iou_collisions.append(
                    f"XY IoU >= 0.72 ({best_iou:.3f} @ {orient} [0°={iou_0:.3f}, 90°={iou_90:.3f}]): {id_i} vs {id_j}"
                )

    print(f"\n[4] ALL-36-AGENT ({n_h} Heroes, Flat+Curved) EXACT 0.5 mm 0°/90° XY SILHOUETTE IoU (< 0.72):")
    for k in sorted(worst_by_b3):
        im, ori, partner = worst_by_b3[k]
        tag = "PASS" if im < 0.72 else "FAIL"
        print(f"  [{tag:4s}] {k:9s} | max_xy_IoU={im:.3f} ({ori:3s}) vs {partner}")

    for c in iou_collisions:
        errors.append(c)

    if errors:
        raise RuntimeError("FULL 36-AGENT MW_103 AUDIT FAILED:\n  - " + "\n  - ".join(errors))
    print(f"\n[FULL 36-AGENT MW_103 FORENSIC AUDIT PASSED 100%! ({n_h} Heroes checked @ 0° & 90°, 0 collisions, 0 dupes)]")


# ===========================================================================
# REVIEW COLLAGES (REFS + BESPOKE HEROES + FLAGGED BOARDS) & BUILD ORCHESTRATION
# ===========================================================================
def build_ref_inspection_sheet(out_jpg: Path) -> Path:
    """Compose a compact inspection contact sheet showing EVERY ref image in C027-C036."""
    sroot = get_series_root(SERIES_CODE)
    tiles: list[tuple[str, Path]] = []
    for q in get_ref_queries():
        rdir = sroot / f"{q.code}_{q.slug}_Accessories" / "01_Reference_Photos"
        if not rdir.exists():
            continue
        for p in sorted(rdir.iterdir()):
            if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                with Image.open(p) as im:
                    w, h = im.size
                tiles.append((f"{q.code}: {p.name[:34]} ({w}x{h})", p))
    cols = 6
    rows = max(1, (len(tiles) + cols - 1) // cols)
    tw, th, hdr = 260, 290, 44
    canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (22, 24, 30))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas.width, hdr - 1], fill=(32, 38, 52))
    draw.text((12, 12), f"MW_103 Batch 3 (C027-C036) ALL REFERENCE AUDIT SHEET ({len(tiles)} images)", fill=(255, 224, 120))
    for i, (lbl, p) in enumerate(tiles):
        r, c = divmod(i, cols)
        x0, y0 = c * tw, hdr + r * th
        draw.rectangle([x0 + 3, y0 + 3, x0 + tw - 3, y0 + th - 3], fill=(242, 244, 248), outline=(72, 82, 102), width=1)
        draw.rectangle([x0 + 3, y0 + 3, x0 + tw - 3, y0 + 26], fill=(28, 32, 42))
        draw.text((x0 + 7, y0 + 8), lbl[:38], fill=(235, 240, 255))
        im = Image.open(p).convert("RGB")
        im.thumbnail((tw - 14, th - 36), Image.Resampling.LANCZOS)
        canvas.paste(im, (x0 + (tw - im.width) // 2, y0 + 30 + (th - 36 - im.height) // 2))
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, format="JPEG", quality=88)
    print(f"[REF SHEET OK] Saved {len(tiles)} images -> {out_jpg} ({canvas.width}x{canvas.height})", flush=True)
    return out_jpg


def build_b3_heroes_and_flagged_collages(out_heroes_jpg: Path, out_flagged_jpg: Path) -> tuple[Path, Path]:
    """Compose compact 1280px review collages for ALL 10 Batch 3 Hero Boards AND ALL Flagged Organic Boards."""
    sroot = get_series_root(SERIES_CODE)
    h_boards: list[tuple[str, Path]] = []
    f_boards: list[tuple[str, Path]] = []
    for sp in ZZZ_B3_CHARACTER_SPECS:
        cdir = sroot / f"{sp['code']}_{sp['slug']}_Accessories"
        hp = cdir / "07_Real_Print_Photos" / f"05_{SERIES_CODE}_{sp['code']}_Bespoke_Heroes_Proof.png"
        if hp.exists():
            h_boards.append((f"{sp['code']} {sp['slug']}", hp))
        fp = cdir / "01_Reference_Photos" / "FLAGGED_FOR_MANUAL_SCULPT" / f"00_{SERIES_CODE}_{sp['code']}_FLAGGED_MANUAL_SCULPT_BOARD.png"
        if fp.exists():
            f_boards.append((f"{sp['code']} {sp['slug']}", fp))

    # 1. Heroes Collage (2 cols x 5 rows)
    cols = 2
    rows = max(1, (len(h_boards) + cols - 1) // cols)
    tw, th, hdr = 640, 440, 44
    canvas = Image.new("RGB", (cols * tw, hdr + rows * th), (14, 16, 22))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, cols * tw, hdr - 1], fill=(28, 34, 48))
    draw.text((14, 12), f"MW_103 Zenless Zone Zero Batch 3 (C027-C036) — Bespoke Heroes Collage ({len(h_boards)}/10 Agents)", fill=(255, 224, 120))
    for i, (_, bp) in enumerate(h_boards):
        r, c = divmod(i, cols)
        im = Image.open(bp).convert("RGB")
        im.thumbnail((tw - 10, th - 10), Image.Resampling.LANCZOS)
        canvas.paste(im, (c * tw + (tw - im.width) // 2, hdr + r * th + (th - im.height) // 2))
        draw.rectangle([c * tw + 2, hdr + r * th + 2, (c + 1) * tw - 2, hdr + (r + 1) * th - 2], outline=(58, 66, 88), width=1)
    out_heroes_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_heroes_jpg, format="JPEG", quality=90)
    print(f"[HEROES COLLAGE OK] Saved {len(h_boards)}/10 boards -> {out_heroes_jpg} ({canvas.width}x{canvas.height})", flush=True)

    # 2. Flagged Organic Boards Collage (2 cols x 3 rows)
    f_cols = 2
    f_rows = max(1, (len(f_boards) + f_cols - 1) // f_cols)
    ftw, fth = 640, 380
    f_canvas = Image.new("RGB", (f_cols * ftw, hdr + f_rows * fth), (20, 16, 20))
    f_draw = ImageDraw.Draw(f_canvas)
    f_draw.rectangle([0, 0, f_cols * ftw, hdr - 1], fill=(110, 30, 40))
    f_draw.text((14, 12), f"MW_103 Batch 3 (C027-C036) — Flagged Complex Organic Boards ({len(f_boards)} Agents)", fill=(255, 232, 190))
    for i, (_, bp) in enumerate(f_boards):
        r, c = divmod(i, f_cols)
        im = Image.open(bp).convert("RGB")
        im.thumbnail((ftw - 10, fth - 10), Image.Resampling.LANCZOS)
        f_canvas.paste(im, (c * ftw + (ftw - im.width) // 2, hdr + r * fth + (fth - im.height) // 2))
        f_draw.rectangle([c * ftw + 2, hdr + r * fth + 2, (c + 1) * ftw - 2, hdr + (r + 1) * fth - 2], outline=(160, 72, 82), width=1)
    out_flagged_jpg.parent.mkdir(parents=True, exist_ok=True)
    f_canvas.save(out_flagged_jpg, format="JPEG", quality=90)
    print(f"[FLAGGED COLLAGE OK] Saved {len(f_boards)} boards -> {out_flagged_jpg} ({f_canvas.width}x{f_canvas.height})", flush=True)
    return out_heroes_jpg, out_flagged_jpg


def run_build(only_codes: set[str] | None = None, render_blender: bool = True, rebuild_index: bool = True) -> None:
    t_all = time.time()
    sroot = get_series_root(SERIES_CODE)
    specs = [sp for sp in ZZZ_B3_CHARACTER_SPECS if not only_codes or sp["code"] in only_codes]
    summary: list[dict[str, Any]] = []
    failures: list[tuple[str, str]] = []

    for sp in specs:
        stl_dir = sroot / f"{sp['code']}_{sp['slug']}_Accessories" / "05_Final_STL_Under500k"
        if stl_dir.exists():
            expected_stls = {f"MW103_{sp['code']}_{p['id']}_{p['slug']}_x{p['qty']}_mm.stl" for p in sp["parts"]}
            for old_stl in stl_dir.glob("*.stl"):
                if old_stl.name not in expected_stls:
                    print(f"  [CLEAN STALE STL] Removing renamed STL: {old_stl.name}", flush=True)
                    old_stl.unlink()
        try:
            last_exc: Exception | None = None
            man = None
            for attempt in range(3):
                try:
                    man = run_series_character_build(
                        SERIES_CODE,
                        sp,
                        render_blender=render_blender,
                        write_listing=True,
                        strict_qa=True,
                        rebuild_series_index_after=False,
                    )
                    break
                except (FileNotFoundError, OSError, ValueError) as io_exc:
                    if isinstance(io_exc, ValueError) and "string is not a file" not in str(io_exc):
                        raise
                    last_exc = io_exc
                    print(f"  [DRIVE RETRY {attempt + 1}/3] {sp['code']}: {io_exc}", flush=True)
                    time.sleep(2.5)
            if man is None:
                raise last_exc or RuntimeError("Unknown build error")
            b3 = man.get("bambu_3mf_profile") or {}
            summary.append({
                "code": sp["code"],
                "name": sp["name"],
                "stls": man["total_unique_stls"],
                "pcs": man["total_printed_pieces"],
                "pla_g": man["total_full_costume_pla_g"],
                "plates": b3.get("plate_count", 0),
                "flagged": len(man.get("flagged_complex_for_manual_sculpt", [])),
                "qa": "PASS" if man.get("qa_audit", {}).get("passed") else "FAIL",
            })
        except Exception as exc:
            print(f"\n  [CHAR FAIL] {sp['code']} {sp['name']}: {exc}", flush=True)
            failures.append((sp["code"], str(exc)))

    if rebuild_index:
        idx_p = rebuild_series_index(SERIES_CODE)
        print(f"\n[SERIES INDEX REBUILT] {idx_p}")

    dist = audit_series_distinctness(sroot)
    print(
        f"[DISTINCTNESS AUDIT] passed={dist['passed']} | chars={dist['characters_scanned']} "
        f"| heroes={dist['heroes_scanned']} | duplicates={len(dist['duplicates'])}"
    )

    print(f"\n{'='*96}")
    print(f"MW_103 BATCH 3 BUILD COMPLETE ({len(summary)} passed, {len(failures)} failed) in {time.time() - t_all:.1f}s")
    print(f"{'Code':6s} | {'Character':44s} | {'STLs':4s} | {'Pcs':4s} | {'PLA(g)':7s} | {'3MF':5s} | {'Flag':4s} | {'QA'}")
    print("-" * 96)
    for row in summary:
        print(
            f"{row['code']:6s} | {row['name'][:44]:44s} | {row['stls']:4d} | {row['pcs']:4d} | "
            f"{row['pla_g']:7.1f} | {row['plates']:2d}p   | {row['flagged']:4d} | {row['qa']}"
        )
    if failures:
        print("\nFAILURES:")
        for fc, fe in failures:
            print(f"  - {fc}: {fe}")
        raise RuntimeError(f"{len(failures)} character(s) failed QA: {[f[0] for f in failures]}")
    if not dist["passed"]:
        raise RuntimeError(f"DUPLICATE HEROES DETECTED: {json.dumps(dist['duplicates'], indent=2)}")


def main() -> None:
    ap = argparse.ArgumentParser(description="MW_103 Zenless Zone Zero Batch 3 (C027-C036) Cosplay Accessories")
    ap.add_argument("--pull-refs", action="store_true", help="Pull and verify canonical references for C027-C036")
    ap.add_argument("--clean-refs", action="store_true", help="Enforce strict reference hygiene on C027-C036")
    ap.add_argument("--ref-collage", action="store_true", help="Build full C027-C036 reference audit sheet in %TEMP%")
    ap.add_argument("--build", action="store_true", help="Build CAD, .3mf, Blender renders, listings, QA")
    ap.add_argument("--no-render", action="store_true", help="Skip Blender rendering (fast geometry + 3MF QA pass)")
    ap.add_argument("--only", type=str, default="", help="Comma-separated codes e.g. C027,C028")
    ap.add_argument("--audit-all", action="store_true", help="Run full 36-agent MW_103 richness/genus/open-lens/0°+90° IoU/SHA audit")
    ap.add_argument("--collage", action="store_true", help="Compose 1280px Batch 3 heroes + flagged boards collages in %TEMP%")
    args = ap.parse_args()
    only = {c.strip().upper() for c in args.only.split(",") if c.strip()} if args.only else None

    if args.pull_refs:
        REF_HTTP_HEADERS["User-Agent"] = REF_WIKI_HEADERS["User-Agent"]
        REF_HTTP_HEADERS["Accept"] = "application/json,text/html,image/png,image/jpeg,image/webp,*/*;q=0.8"
        proof_out = Path(tempfile.gettempdir()) / "mw103_b3_refs_raw_proof.png"
        queries = [q for q in get_ref_queries() if not only or q.code in only]
        pull_series_references(SERIES_CODE, queries, proof_out=proof_out, max_imgs_per_char=4)
        enforce_batch3_ref_hygiene()

    if args.clean_refs:
        enforce_batch3_ref_hygiene(only_codes=only)

    if args.ref_collage:
        build_ref_inspection_sheet(Path(tempfile.gettempdir()) / "mw103_b3_refs_audit.jpg")

    if args.build:
        run_build(only_codes=only, render_blender=not args.no_render, rebuild_index=True)

    if args.audit_all:
        run_full_mw103_36_agent_audit(require_renders=not args.no_render)

    if args.collage:
        tmp = Path(tempfile.gettempdir())
        build_b3_heroes_and_flagged_collages(tmp / "mw103_b3_heroes_collage.jpg", tmp / "mw103_b3_flagged_collage.jpg")


if __name__ == "__main__":
    main()
