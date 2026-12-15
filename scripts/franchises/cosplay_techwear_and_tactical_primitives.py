#!/usr/bin/env python3
"""
Reusable Zero-Tripo Procedural CAD Library: Techwear, Tactical Hardware,
Visors, Respirators, Cybernetic Spine Links, Clock Dials & Heraldic Medallions
==============================================================================
Part of the `@CosplayDad3D` Multi-Franchise Cosplay STL Engine (`MW_101`–`MW_117`).

All functions return verified `manifold3d.Manifold` (`Error.NoError`) solids
resting flat on `Z = 0` (or Face-UP `+Z` grounded at `min_z = 0` when curved),
combining `build123d` mechanical chamfers/fillets/extruded text (`_bd_to_manifold`)
with `manifold3d` boolean relief, `mw99_hero_sculpt_engine` C^2 ribbons & gems,
and zero-support hidden cosplay rear mounts.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import build123d as bd
import manifold3d as mf
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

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
    apply_mw99_dome_wrap,
    build_sculpted_ribbon_mm,
    clip_flat_back_mm,
    make_beveled_diamond_bezel_mm,
    make_domed_bead_mm,
    make_faceted_diamond_gem_mm,
    make_orthogonal_4pt_star_mm,
    make_radial_star_mm,
    prof_baroque_keel,
)


# ---------------------------------------------------------------------------
# Internal Core Helpers (Standalone-Safe)
# ---------------------------------------------------------------------------
def _bd_to_manifold(
    shape: Any,
    tol: float = 0.05,
    ang_tol: float = 0.15,
    name: str = "bd_solid",
) -> mf.Manifold:
    """
    Tessellate any `build123d` Solid/Compound/Part, weld unwelded BREP face
    seams at 0.0001 mm quantization, strip degenerate triangles, enforce
    positive signed-volume winding, and assert `Error.NoError`.
    """
    obj = shape.part if hasattr(shape, "part") else shape
    if hasattr(obj, "wrapped") and hasattr(obj, "tessellate"):
        raw_v, raw_t = obj.tessellate(tol, ang_tol)
    else:
        raise TypeError(f"Unsupported build123d shape for '{name}': {type(shape)}")

    if not raw_v or not raw_t:
        raise RuntimeError(f"build123d tessellation produced empty mesh for '{name}'")

    verts = np.array(
        [(float(v.X), float(v.Y), float(v.Z)) if hasattr(v, "X") else (float(v[0]), float(v[1]), float(v[2])) for v in raw_v],
        dtype=np.float64,
    )
    tris = np.asarray(raw_t, dtype=np.int64)

    vq = np.round(verts * 10000.0).astype(np.int64)
    _, idx_first, inv = np.unique(vq, axis=0, return_index=True, return_inverse=True)
    v_w = verts[idx_first]
    t_w = inv[tris]

    keep = (t_w[:, 0] != t_w[:, 1]) & (t_w[:, 1] != t_w[:, 2]) & (t_w[:, 2] != t_w[:, 0])
    t_w = t_w[keep]

    v0, v1, v2 = v_w[t_w[:, 0]], v_w[t_w[:, 1]], v_w[t_w[:, 2]]
    vol6 = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))))
    if vol6 < 0.0:
        t_w = t_w[:, [0, 2, 1]]
        vol6 = -vol6
    if vol6 < 1e-6:
        raise RuntimeError(f"build123d mesh '{name}' has near-zero volume ({vol6 / 6.0:.6f})")

    solid = mf.Manifold(
        mf.Mesh(vert_properties=v_w.astype(np.float32), tri_verts=t_w.astype(np.uint32))
    )
    if solid.status() != mf.Error.NoError:
        raise RuntimeError(f"build123d -> manifold failed on '{name}': {solid.status()}")
    return solid


def _ensure_ccw(pts: np.ndarray) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    x, y = arr[:, 0], arr[:, 1]
    area2 = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    return arr[::-1].copy() if area2 < 0.0 else arr.copy()


def _ground_manifold(m: mf.Manifold, center_xy: bool = True) -> mf.Manifold:
    bb = m.bounding_box()
    tx = -0.5 * (bb[0] + bb[3]) if center_xy else 0.0
    ty = -0.5 * (bb[1] + bb[4]) if center_xy else 0.0
    return m.translate([tx, ty, -bb[2]])


def _offset_polygon_inward(pts_ccw: np.ndarray, inset: float) -> np.ndarray:
    pts = _ensure_ccw(pts_ccw)
    N = len(pts)
    out = np.zeros_like(pts)
    for i in range(N):
        p_prev = pts[(i - 1) % N]
        p_curr = pts[i]
        p_next = pts[(i + 1) % N]
        e1 = p_curr - p_prev
        e2 = p_next - p_curr
        l1 = max(float(np.hypot(e1[0], e1[1])), 1e-9)
        l2 = max(float(np.hypot(e2[0], e2[1])), 1e-9)
        e1 /= l1
        e2 /= l2
        n1 = np.array([-e1[1], e1[0]])
        n2 = np.array([-e2[1], e2[0]])
        bis = n1 + n2
        bl = float(np.hypot(bis[0], bis[1]))
        if bl < 1e-6:
            bis = n1
            scale = inset
        else:
            bis /= bl
            cos_half = max(float(np.dot(bis, n1)), 0.35)
            scale = min(inset / cos_half, 2.2 * inset)
        out[i] = p_curr + scale * bis
    return out


def _subdivide_polygon(pts: np.ndarray, max_edge: float = 2.6) -> np.ndarray:
    pts = np.asarray(pts, dtype=np.float64)
    out = []
    N = len(pts)
    for i in range(N):
        p0 = pts[i]
        p1 = pts[(i + 1) % N]
        d = float(np.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        n_sub = max(1, int(math.ceil(d / max(max_edge, 0.25))))
        for k in range(n_sub):
            t = k / float(n_sub)
            out.append(p0 * (1.0 - t) + p1 * t)
    return np.asarray(out, dtype=np.float64)


def _is_strictly_convex_ccw(pts: np.ndarray) -> bool:
    """Return True iff closed 2D polygon `pts` (already CCW) has zero concave reflex vertices."""
    n = len(pts)
    if n < 3:
        return False
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        c = pts[(i + 2) % n]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cross < -1e-6:
            return False
    return True


def _polygon_offset_is_clean(pts: np.ndarray) -> bool:
    """Return True iff offset polygon `pts` remains strictly convex, positively oriented, and non-self-intersecting."""
    if len(pts) < 3 or not _is_strictly_convex_ccw(pts):
        return False
    x, y = pts[:, 0], pts[:, 1]
    raw_area = 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    if raw_area <= 0.25:
        return False
    cs = mf.CrossSection([pts.tolist()])
    cl_area = float(cs.area())
    return abs(cl_area - raw_area) <= max(0.25, 0.015 * raw_area)


def _beveled_poly(
    pts_ccw: np.ndarray,
    z_thick: float = 5.0,
    bevel: float = 0.85,
    z_base: float = 0.0,
    bot_bevel: float = 0.25,
    center_peak_add: float = 0.0,
    name: str = "bev_poly",
) -> mf.Manifold:
    outer = _ensure_ccw(pts_ccw)
    b = max(0.18, min(float(bevel), 0.44 * z_thick))
    bb = max(0.0, min(float(bot_bevel), 0.4 * b))

    # Fast exact centroid-fan prism ONLY when polygon is strictly convex AND inward offsets stay clean
    if _is_strictly_convex_ccw(outer):
        r_top = _offset_polygon_inward(outer, b)
        r_bot = _offset_polygon_inward(outer, bb) if bb > 0.05 else outer
        if _polygon_offset_is_clean(r_top) and (bb <= 0.05 or _polygon_offset_is_clean(r_bot)):
            c = outer.mean(axis=0)
            if bb > 0.05:
                return make_prism_from_rings(
                    rings_xy=[r_bot, outer, outer, r_top],
                    rings_z=[z_base, z_base + bb, z_base + z_thick - b, z_base + z_thick],
                    close_bot_pt=[float(c[0]), float(c[1]), z_base],
                    close_top_pt=[float(c[0]), float(c[1]), z_base + z_thick + center_peak_add],
                    name=name,
                )
            return make_prism_from_rings(
                rings_xy=[outer, outer, r_top],
                rings_z=[z_base, z_base + z_thick - b, z_base + z_thick],
                close_bot_pt=[float(c[0]), float(c[1]), z_base],
                close_top_pt=[float(c[0]), float(c[1]), z_base + z_thick + center_peak_add],
                name=name,
            )

    # Non-convex or sharp-tipped polygon: exact Clipper2 CrossSection stepped-bevel extrusion
    # (guarantees zero centroid-fan concave folded webs, zero upward Z=0 faces, zero detached tip micro-islands!)
    cs0 = mf.CrossSection([outer.tolist()])
    if float(cs0.area()) <= 1e-4:
        cs0 = mf.CrossSection([outer[::-1].tolist()])
    if float(cs0.area()) <= 1e-4:
        # Degenerate fallback
        return mf.Manifold.cube([1.0, 1.0, max(0.5, z_thick)], True).translate([0.0, 0.0, z_base + 0.5 * z_thick])

    slices: list[mf.Manifold] = []
    z_main_lo = float(z_base)
    if bb > 0.05:
        cs_bot = cs0.offset(-bb, mf.JoinType.Round)
        if float(cs_bot.area()) > 1e-3:
            slices.append(cs_bot.extrude(bb + 0.06).translate([0.0, 0.0, z_base]))
            z_main_lo = z_base + bb * 0.55

    z_main_hi = z_base + z_thick - b
    if z_main_hi > z_main_lo + 0.08:
        slices.append(cs0.extrude(z_main_hi - z_main_lo + 0.10).translate([0.0, 0.0, z_main_lo]))
    else:
        slices.append(cs0.extrude(max(0.25, z_thick - 0.5 * b)).translate([0.0, 0.0, z_base]))

    n_steps = 4
    step_h = b / float(n_steps)
    for k in range(1, n_steps + 1):
        d = b * (k / float(n_steps))
        cs_k = cs0.offset(-d, mf.JoinType.Round)
        if float(cs_k.area()) <= 1e-3:
            break
        z0_k = z_main_hi + step_h * (k - 1) - 0.08
        slices.append(cs_k.extrude(step_h + 0.08).translate([0.0, 0.0, z0_k]))

    if center_peak_add > 0.15:
        n_pk = 3
        pk_h = float(center_peak_add) / float(n_pk)
        for k in range(1, n_pk + 1):
            d_pk = b + min(3.5, 0.9 * b) * (k / float(n_pk))
            cs_pk = cs0.offset(-d_pk, mf.JoinType.Round)
            if float(cs_pk.area()) <= 1e-3:
                break
            z0_pk = z_base + z_thick + pk_h * (k - 1) - 0.06
            slices.append(cs_pk.extrude(pk_h + 0.06).translate([0.0, 0.0, z0_pk]))

    res = mf.Manifold.batch_boolean(slices, mf.OpType.Add)
    # Keep strictly primary monolithic island if an extreme thin-tip offset ever pinches off a microscopic speck
    parts = res.decompose()
    if len(parts) > 1:
        parts.sort(key=lambda p: float(p.volume()), reverse=True)
        res = parts[0]
    return res


def _chamfered_box(
    sx: float, sy: float, sz: float, bevel: float = 0.8, cx: float = 0.0, cy: float = 0.0, z0: float = 0.0
) -> mf.Manifold:
    hx, hy = 0.5 * sx, 0.5 * sy
    c_xy = min(bevel * 1.15, 0.28 * min(sx, sy))
    pts = np.array([
        [-hx + c_xy, -hy], [hx - c_xy, -hy], [hx, -hy + c_xy], [hx, hy - c_xy],
        [hx - c_xy, hy], [-hx + c_xy, hy], [-hx, hy - c_xy], [-hx, -hy + c_xy],
    ], dtype=np.float64)
    return _beveled_poly(pts, z_thick=sz, bevel=bevel, z_base=z0, bot_bevel=min(0.25, 0.35 * bevel)).translate([cx, cy, 0.0])


def _beveled_slot_cutter(
    w: float, h: float, z0: float, z1: float, flare: float = 0.75, cx: float = 0.0, cy: float = 0.0
) -> mf.Manifold:
    """Create a through-slot cutter with crisp 45-deg top & bottom lead-in bevels so straps never fray."""
    hw, hh = 0.5 * w, 0.5 * h
    c = min(1.2, 0.28 * min(w, h))
    core = np.array([
        [-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c],
        [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c],
    ], dtype=np.float64)
    flared = np.array([
        [-hw - flare + c, -hh - flare], [hw + flare - c, -hh - flare],
        [hw + flare, -hh - flare + c], [hw + flare, hh + flare - c],
        [hw + flare - c, hh + flare], [-hw - flare + c, hh + flare],
        [-hw - flare, hh + flare - c], [-hw - flare, -hh - flare + c],
    ], dtype=np.float64)
    m = make_prism_from_rings(
        rings_xy=[flared, core, core, flared],
        rings_z=[z0 - 0.6, z0 + flare, z1 - flare, z1 + 0.6],
        close_bot_pt=[0.0, 0.0, z0 - 0.6],
        close_top_pt=[0.0, 0.0, z1 + 0.6],
        name="beveled_slot",
    )
    return m.translate([cx, cy, 0.0])


def _hex_bolt_boss(cx: float, cy: float, r_outer: float = 2.6, z_base: float = 0.0, z_top: float = 5.0) -> mf.Manifold:
    """Crisp recessed socket-head hex bolt boss for high-detail tactical realism."""
    ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
    head = mf.Manifold.cylinder(z_top - z_base, r_outer, r_outer * 0.86, circular_segments=18).translate([cx, cy, z_base])
    sock_pts = np.column_stack([0.46 * r_outer * np.cos(ang), 0.46 * r_outer * np.sin(ang)])
    sock = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(sock_pts)]), 1.6).translate([cx, cy, z_top - 1.1])
    return head - sock


def _gear_polygon(n_teeth: int, r_root: float, r_tip: float, tooth_frac: float = 0.44) -> np.ndarray:
    """Exact involute-style trapezoidal spur gear 2D CCW polygon."""
    pts = []
    step = 2.0 * math.pi / n_teeth
    for k in range(n_teeth):
        a0 = k * step
        a1 = a0 + step * (0.5 - 0.5 * tooth_frac)
        a2 = a1 + step * 0.09
        a3 = a0 + step * (0.5 + 0.5 * tooth_frac) - step * 0.09
        a4 = a0 + step * (0.5 + 0.5 * tooth_frac)
        pts.append((r_root * math.cos(a0), r_root * math.sin(a0)))
        pts.append((r_root * math.cos(a1), r_root * math.sin(a1)))
        pts.append((r_tip * math.cos(a2), r_tip * math.sin(a2)))
        pts.append((r_tip * math.cos(a3), r_tip * math.sin(a3)))
        pts.append((r_root * math.cos(a4), r_root * math.sin(a4)))
    return _ensure_ccw(np.asarray(pts, dtype=np.float64))


def _apply_safe_rear_mount(
    body: mf.Manifold, mount: str, w_mm: float, h_mm: float, z_floor_avail: float, cy_hint: float = 0.0
) -> mf.Manifold:
    """Apply genuine zero-support Z=0 rear cosplay mounts without ever breaking through the front."""
    mt = (mount or "none").lower().strip()
    if mt == "none" or z_floor_avail < 3.0:
        return body

    max_d = min(2.05, z_floor_avail - 1.35)
    if max_d < 1.25:
        return body

    if mt in ("brooch_magnet", "brooch"):
        if w_mm >= 34.0:
            body = apply_brooch_pin_channel(body, cx=0.0, cy=cy_hint, length=min(28.0, 0.58 * w_mm), width=5.4, depth=min(1.65, max_d))
        if mt == "brooch_magnet":
            body = apply_magnet_pocket(body, cx=0.0, cy=cy_hint, dia=8.2 if min(w_mm, h_mm) >= 32.0 else 6.2, depth=min(1.95, max_d))
    elif mt in ("magnet", "bail_and_magnet"):
        body = apply_magnet_pocket(body, cx=0.0, cy=cy_hint, dia=8.2 if min(w_mm, h_mm) >= 32.0 else 6.2, depth=min(1.95, max_d))
    elif mt == "stitch":
        if z_floor_avail >= 3.8:
            body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=cy_hint, bar_width=3.0, bar_thick=1.15, tunnel_w=2.2, tunnel_h=1.25, pocket_len=1.9, axis="x")
    elif mt == "hair_clip":
        if z_floor_avail >= 4.2:
            body = apply_recessed_stitch_tunnel(
                body, cx=0.0, cy=cy_hint,
                bar_width=6.0 if w_mm >= 44.0 else 4.2,
                bar_thick=1.2,
                tunnel_w=9.8 if w_mm >= 44.0 else 6.8,
                tunnel_h=min(2.15, z_floor_avail - 2.3),
                pocket_len=3.2,
                axis="x",
            )
    elif mt == "magnet_stitch":
        # Twin flanking Ø8.2mm magnet pockets + twin central stitch tunnels!
        mx = 0.25 * w_mm
        body = apply_magnet_pocket(body, cx=-mx, cy=cy_hint, dia=8.2, depth=min(2.05, max_d))
        body = apply_magnet_pocket(body, cx=mx, cy=cy_hint, dia=8.2, depth=min(2.05, max_d))
        if z_floor_avail >= 4.0:
            body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=cy_hint + 0.16 * h_mm, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
            body = apply_recessed_stitch_tunnel(body, cx=0.0, cy=cy_hint - 0.16 * h_mm, bar_width=3.2, bar_thick=1.25, tunnel_w=2.4, tunnel_h=1.45, pocket_len=2.2, axis="x")
    return body


def _make_clean_underside_bridge(
    cx: float, cy: float, tun_w: float = 14.0, tun_h: float = 3.0, length: float = 10.5, axis: str = "y", base_embed: float = 1.6
) -> mf.Manifold:
    """Pre-slotted underside elastic bridge (zero front breakthrough, exact +1 genus)."""
    w_out = tun_w + 4.8
    z_bot = -(tun_h + 2.6)
    b_pts = np.array([
        [-0.5 * w_out + 1.0, -0.5 * length], [0.5 * w_out - 1.0, -0.5 * length],
        [0.5 * w_out, -0.5 * length + 1.0], [0.5 * w_out, 0.5 * length - 1.0],
        [0.5 * w_out - 1.0, 0.5 * length], [-0.5 * w_out + 1.0, 0.5 * length],
        [-0.5 * w_out, 0.5 * length - 1.0], [-0.5 * w_out, -0.5 * length + 1.0],
    ], dtype=np.float64)
    block = mf.Manifold.extrude(mf.CrossSection([_ensure_ccw(b_pts)]), abs(z_bot) + base_embed).translate([0.0, 0.0, z_bot])
    hw = 0.5 * tun_w
    z0 = z_bot + 1.5
    roof = min(1.5, 0.34 * tun_w)
    poly = [(-hw, z0), (hw, z0), (hw, z0 + tun_h), (hw - roof, z0 + tun_h + roof), (-hw + roof, z0 + tun_h + roof), (-hw, z0 + tun_h)]
    cut = mf.Manifold.extrude(mf.CrossSection([poly]), length + 4.0).translate([0.0, 0.0, -0.5 * (length + 4.0)]).rotate([90.0, 0.0, 0.0])
    m = block - cut
    if axis == "x":
        m = m.rotate([0.0, 0.0, 90.0])
    return m.translate([cx, cy, 0.0])


# ---------------------------------------------------------------------------
# 1. Tactical Quick-Release Buckles (`cobra` | `side_release` | `hex_clasp`)
# ---------------------------------------------------------------------------
def make_tactical_qr_buckle(
    webbing_w_mm: float = 25.0,
    style: str = "cobra",
    z_thick: float = 8.4,
    clearance_mm: float = 0.22,
    part: str = "male",
) -> mf.Manifold:
    """
    Crisp chamfered tactical quick-release cosplay buckles (`cobra`, `side_release`, `hex_clasp`)
    in `male`, `female`, or `frame_onepiece` variants, built with `build123d` edge chamfers,
    beveled webbing strap slots, knurled grip ears, and recessed tactical bolts.
    """
    ww = max(14.0, float(webbing_w_mm))
    Z = max(6.0, float(z_thick))
    clr = float(clearance_mm)
    st = style.lower().strip()
    pt = part.lower().strip()
    outer_w = ww + 12.0  # crisp 6 mm side walls around webbing slot

    if st == "cobra":
        if pt == "male":
            # Heavy chamfered AustriAlpin Cobra male buckle: dual-slot ladder bar + twin contoured arrow prongs
            body_l = 22.0
            prong_l = 16.5
            hw = 0.5 * outer_w
            with bd.BuildPart() as bp:
                with bd.BuildSketch():
                    pts = [
                        (-hw + 3.0, -body_l), (hw - 3.0, -body_l),
                        (hw, -body_l + 3.0), (hw, 0.0),
                        (hw - 3.2, 3.0), (0.34 * ww, 3.0),
                        (0.34 * ww, prong_l - 4.2), (0.40 * ww, prong_l - 3.0),
                        (0.32 * ww, prong_l), (0.14 * ww, prong_l),
                        (0.14 * ww, 3.0), (-0.14 * ww, 3.0),
                        (-0.14 * ww, prong_l), (-0.32 * ww, prong_l),
                        (-0.40 * ww, prong_l - 3.0), (-0.34 * ww, prong_l - 4.2),
                        (-0.34 * ww, 3.0), (-hw + 3.2, 3.0),
                        (-hw, 0.0), (-hw, -body_l + 3.0),
                    ]
                    bd.Polygon(*pts, align=None)
                bd.extrude(amount=Z)
                try:
                    top_e = bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05)
                    bd.chamfer(top_e, length=1.15)
                except Exception:
                    pass
                try:
                    bot_e = bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05)
                    bd.chamfer(bot_e, length=0.45)
                except Exception:
                    pass
            m = _bd_to_manifold(bp, tol=0.04, ang_tol=0.12, name="cobra_male")
            # Beveled twin webbing slots + stepped top armor accent pocket + 2 decorative side rivets
            s1 = _beveled_slot_cutter(ww + 1.4, 5.2, 0.0, Z, flare=0.85, cx=0.0, cy=-15.5)
            s2 = _beveled_slot_cutter(ww + 1.4, 4.6, 0.0, Z, flare=0.80, cx=0.0, cy=-6.8)
            # Prong thickness step down slightly for realistic interlocking look
            prong_step = mf.Manifold.cube([ww, prong_l + 4.0, 2.2], center=False).translate([-0.5 * ww, 2.2, Z - 1.8])
            # Recessed tactical chamfer channel across bridge
            chan = _chamfered_box(0.56 * ww, 3.0, 1.8, bevel=0.4, cx=0.0, cy=-1.0, z0=Z - 1.2)
            bolts = _hex_bolt_boss(-hw + 3.4, -10.8, 2.1, Z - 2.0, Z + 0.5) + _hex_bolt_boss(hw - 3.4, -10.8, 2.1, Z - 2.0, Z + 0.5)
            return _ground_manifold((m - (s1 + s2 + prong_step + chan)) + bolts, center_xy=True)

        elif pt == "female":
            # Heavy chamfered Cobra female receiver with twin knurled brass-style side release ears!
            hw = 0.5 * outer_w
            ear_x = hw + 5.8
            with bd.BuildPart() as bp:
                with bd.BuildSketch():
                    pts = [
                        (-hw + 3.0, -24.0), (hw - 3.0, -24.0),
                        (hw, -21.0), (hw, -4.0),
                        (ear_x, -2.5), (ear_x, 5.5), (hw, 7.0),
                        (hw, 14.0), (hw - 3.5, 17.0),
                        (-hw + 3.5, 17.0), (-hw, 14.0),
                        (-hw, 7.0), (-ear_x, 5.5), (-ear_x, -2.5),
                        (-hw, -4.0), (-hw, -21.0),
                    ]
                    bd.Polygon(*pts, align=None)
                bd.extrude(amount=Z)
                try:
                    top_e = bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05)
                    bd.chamfer(top_e, length=1.15)
                except Exception:
                    pass
                try:
                    bot_e = bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05)
                    bd.chamfer(bot_e, length=0.45)
                except Exception:
                    pass
            m = _bd_to_manifold(bp, tol=0.04, ang_tol=0.12, name="cobra_female")
            # Beveled webbing slot at rear
            slot = _beveled_slot_cutter(ww + 1.4, 5.8, 0.0, Z, flare=0.85, cx=0.0, cy=-15.5)
            # Precision receiving mouth channel (+clearance_mm per side!)
            mouth_w = 0.72 * ww + 2.0 * clr
            mouth_h = max(3.6, Z - 3.4) + 2.0 * clr
            mouth = mf.Manifold.cube([mouth_w, 16.5, mouth_h], center=False).translate([-0.5 * mouth_w, 2.0, 0.5 * (Z - mouth_h)])
            # Knurled tactile grip grooves on left & right release ears + top recessed tech bay + 4 rivets
            knurls = []
            for ky in (-1.2, 0.6, 2.4, 4.2):
                knurls.append(mf.Manifold.cube([3.0, 0.9, Z + 2.0], center=True).translate([ear_x + 0.6, ky, 0.5 * Z]))
                knurls.append(mf.Manifold.cube([3.0, 0.9, Z + 2.0], center=True).translate([-ear_x - 0.6, ky, 0.5 * Z]))
            top_bay = _chamfered_box(0.68 * ww, 13.0, 2.0, bevel=0.5, cx=0.0, cy=4.5, z0=Z - 1.35)
            # Decorative raised AustriAlpin-style center rib & release-direction chevrons inside top bay!
            bay_rib = _chamfered_box(0.56 * ww, 2.2, 1.35, bevel=0.35, cx=0.0, cy=4.5, z0=Z - 1.5)
            bolts = union_all([
                _hex_bolt_boss(sx * (hw - 4.2), sy, 2.1, Z - 2.0, Z + 0.4)
                for sx in (-1.0, 1.0) for sy in (-8.0, 11.5)
            ])
            return _ground_manifold((m - (slot + mouth + top_bay + union_all(knurls))) + bay_rib + bolts, center_xy=True)

        else:  # frame_onepiece
            # Iconic monolithic cosplay Cobra hero buckle with both beveled strap slots, knurled ears & interlocking V-seam!
            hw = 0.5 * outer_w
            ear_x = hw + 5.6
            with bd.BuildPart() as bp:
                with bd.BuildSketch():
                    pts = [
                        (-hw + 3.2, -26.0), (hw - 3.2, -26.0),
                        (hw, -22.8), (hw, -5.0),
                        (ear_x, -3.5), (ear_x, 4.5), (hw, 6.0),
                        (hw, 22.8), (hw - 3.2, 26.0),
                        (-hw + 3.2, 26.0), (-hw, 22.8),
                        (-hw, 6.0), (-ear_x, 4.5), (-ear_x, -3.5),
                        (-hw, -5.0), (-hw, -22.8),
                    ]
                    bd.Polygon(*pts, align=None)
                bd.extrude(amount=Z)
                try:
                    bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05), length=1.15)
                    bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.45)
                except Exception:
                    pass
            m = _bd_to_manifold(bp, tol=0.04, ang_tol=0.12, name="cobra_onepiece")
            s_bot = _beveled_slot_cutter(ww + 1.4, 5.6, 0.0, Z, flare=0.85, cx=0.0, cy=-17.5)
            s_top = _beveled_slot_cutter(ww + 1.4, 5.6, 0.0, Z, flare=0.85, cx=0.0, cy=17.5)
            seam = mf.Manifold.cube([outer_w + 4.0, 1.3, 2.2], center=True).translate([0.0, 6.8, Z - 0.5])
            bay = _chamfered_box(0.64 * ww, 11.0, 2.0, bevel=0.5, cx=0.0, cy=-2.0, z0=Z - 1.3)
            knurls = [
                mf.Manifold.cube([3.0, 0.9, Z + 2.0], center=True).translate([sx * (ear_x + 0.6), ky, 0.5 * Z])
                for sx in (-1.0, 1.0) for ky in (-2.2, -0.4, 1.4, 3.2)
            ]
            bolts = union_all([
                _hex_bolt_boss(sx * (hw - 4.2), sy, 2.1, Z - 2.0, Z + 0.45)
                for sx in (-1.0, 1.0) for sy in (-9.5, 11.0)
            ])
            return _ground_manifold((m - (s_bot + s_top + seam + bay + union_all(knurls))) + bolts, center_xy=True)

    elif st == "side_release":
        hw = 0.5 * (ww + 10.0)
        if pt == "male":
            # Chamfered tri-prong quick-release buckle male plug
            with bd.BuildPart() as bp:
                with bd.BuildSketch():
                    pts = [
                        (-hw + 2.5, -20.0), (hw - 2.5, -20.0), (hw, -17.5), (hw, 0.0),
                        (hw - 1.5, 19.5), (hw - 4.8, 22.0), (hw - 6.8, 17.5), (hw - 5.2, 2.5),
                        (2.8, 2.5), (2.4, 19.5), (-2.4, 19.5), (-2.8, 2.5),
                        (-hw + 5.2, 2.5), (-hw + 6.8, 17.5), (-hw + 4.8, 22.0), (-hw + 1.5, 19.5),
                        (-hw, 0.0), (-hw, -17.5),
                    ]
                    bd.Polygon(*pts, align=None)
                bd.extrude(amount=Z)
                try:
                    bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05), length=0.95)
                    bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.40)
                except Exception:
                    pass
            m = _bd_to_manifold(bp, tol=0.04, ang_tol=0.12, name="sr_male")
            s1 = _beveled_slot_cutter(ww + 1.2, 4.8, 0.0, Z, flare=0.8, cx=0.0, cy=-14.2)
            s2 = _beveled_slot_cutter(ww + 1.2, 4.4, 0.0, Z, flare=0.75, cx=0.0, cy=-6.2)
            knurls = [
                mf.Manifold.cube([2.4, 0.9, Z + 2.0], center=True).translate([sx * (hw - 0.5), ky, 0.5 * Z])
                for sx in (-1.0, 1.0) for ky in (9.0, 11.8, 14.6, 17.4)
            ]
            return _ground_manifold(m - (s1 + s2 + union_all(knurls)), center_xy=True)

        elif pt == "female":
            with bd.BuildPart() as bp:
                with bd.BuildSketch():
                    pts = [
                        (-hw + 2.5, -18.0), (hw - 2.5, -18.0), (hw + 1.8, -14.0), (hw + 1.8, 18.0),
                        (hw - 1.5, 20.5), (-hw + 1.5, 20.5), (-hw - 1.8, 18.0), (-hw - 1.8, -14.0),
                    ]
                    bd.Polygon(*pts, align=None)
                bd.extrude(amount=Z + 1.6)
                try:
                    bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - (Z + 1.6)) < 0.05), length=1.05)
                except Exception:
                    pass
            m = _bd_to_manifold(bp, tol=0.04, ang_tol=0.12, name="sr_female")
            slot = _beveled_slot_cutter(ww + 1.2, 5.4, 0.0, Z + 1.6, flare=0.8, cx=0.0, cy=-11.2)
            cav = mf.Manifold.cube([2.0 * hw - 1.6 + 2.0 * clr, 24.0, Z - 2.6 + 2.0 * clr], center=False).translate([-(hw - 0.8 + clr), -1.0, 1.3 - clr])
            # Side thumb squeeze cutouts
            thumb = mf.Manifold.cylinder(Z + 4.0, 6.2, 6.2, circular_segments=28).translate([hw + 3.2, 8.5, -1.0])
            top_v = _chamfered_box(0.55 * ww, 10.0, 1.8, bevel=0.45, cx=0.0, cy=7.0, z0=Z + 0.4)
            return _ground_manifold(m - (slot + cav + mirror_x_union(thumb) + top_v), center_xy=True)

        else:  # frame_onepiece
            with bd.BuildPart() as bp:
                with bd.BuildSketch():
                    pts = [
                        (-hw + 2.8, -24.0), (hw - 2.8, -24.0), (hw + 1.2, -19.0), (hw + 1.2, 19.0),
                        (hw - 2.8, 24.0), (-hw + 2.8, 24.0), (-hw - 1.2, 19.0), (-hw - 1.2, -19.0),
                    ]
                    bd.Polygon(*pts, align=None)
                bd.extrude(amount=Z)
                try:
                    bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05), length=1.1)
                except Exception:
                    pass
            m = _bd_to_manifold(bp, tol=0.04, ang_tol=0.12, name="sr_onepiece")
            s1 = _beveled_slot_cutter(ww + 1.2, 5.4, 0.0, Z, flare=0.8, cx=0.0, cy=-16.5)
            s2 = _beveled_slot_cutter(ww + 1.2, 5.4, 0.0, Z, flare=0.8, cx=0.0, cy=16.5)
            thumb = mf.Manifold.cylinder(Z + 4.0, 5.4, 5.4, circular_segments=24).translate([hw + 2.6, 0.0, -1.0])
            groove = _chamfered_box(0.70 * ww, 14.0, 1.8, bevel=0.45, cx=0.0, cy=0.0, z0=Z - 1.1)
            return _ground_manifold(m - (s1 + s2 + mirror_x_union(thumb) + groove), center_xy=True)

    elif st == "hex_clasp":
        # Sci-fi chamfered hexagonal tactical strap clasp (Cyberpunk / Arknights / ZZZ)
        hw = 0.5 * (ww + 13.0)
        hl = 24.0 if pt == "frame_onepiece" else 17.5
        hex_pts = np.array([
            [-0.68 * hw, -hl], [0.68 * hw, -hl], [hw, -0.35 * hl], [hw, 0.35 * hl],
            [0.68 * hw, hl], [-0.68 * hw, hl], [-hw, 0.35 * hl], [-hw, -0.35 * hl],
        ], dtype=np.float64)
        body = _beveled_poly(hex_pts, z_thick=Z, bevel=1.35, bot_bevel=0.45, name="hex_clasp")
        cuts = []
        if pt == "frame_onepiece":
            cuts.append(_beveled_slot_cutter(ww + 1.2, 5.2, 0.0, Z, flare=0.8, cx=0.0, cy=-0.62 * hl))
            cuts.append(_beveled_slot_cutter(ww + 1.2, 5.2, 0.0, Z, flare=0.8, cx=0.0, cy=0.62 * hl))
        else:
            cuts.append(_beveled_slot_cutter(ww + 1.2, 5.2, 0.0, Z, flare=0.8, cx=0.0, cy=-0.52 * hl))
            if pt == "male":
                # Protruding hex snap key + flush magnet bay
                key = _chamfered_box(0.42 * ww - 2.0 * clr, 9.0, Z - 2.4, bevel=0.6, cx=0.0, cy=hl + 3.0, z0=0.0)
                body = body + key
            else:
                # Receiving hex snap mortise (+clearance)
                mort = mf.Manifold.cube([0.42 * ww + 2.0 * clr, 10.0, Z - 2.2 + 2.0 * clr], center=False).translate([-(0.21 * ww + clr), hl - 8.5, -0.5])
                cuts.append(mort)
        # Decorative recessed chevron V-grooves & 2 side hex bolts
        chev = _chamfered_box(0.50 * ww, 3.0, 1.8, bevel=0.4, cx=0.0, cy=2.0, z0=Z - 1.1)
        cuts.append(chev)
        bolts = _hex_bolt_boss(-hw + 4.8, 0.0, 2.2, Z - 2.0, Z + 0.45) + _hex_bolt_boss(hw - 4.8, 0.0, 2.2, Z - 2.0, Z + 0.45)
        return _ground_manifold((body - union_all(cuts)) + bolts, center_xy=True)

    raise ValueError(f"Unknown buckle style '{style}'")


# ---------------------------------------------------------------------------
# 2. Chamfered Faction Badges & Numbered Lapel Plates
# ---------------------------------------------------------------------------
def _badge_shape_poly(shape: str, w_mm: float, h_mm: float) -> np.ndarray:
    hw, hh = 0.5 * w_mm, 0.5 * h_mm
    sh = shape.lower().strip()
    if sh == "hex":
        ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False) + math.pi / 2.0
        return _ensure_ccw(np.column_stack([hw * np.cos(ang), hh * np.sin(ang)]))
    if sh == "oct":
        ang = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
        return _ensure_ccw(np.column_stack([hw * np.cos(ang), hh * np.sin(ang)]))
    if sh == "shield":
        return _ensure_ccw(np.array([
            [-0.86 * hw, hh], [0.86 * hw, hh], [hw, 0.72 * hh], [0.92 * hw, -0.10 * hh],
            [0.54 * hw, -0.68 * hh], [0.0, -hh], [-0.54 * hw, -0.68 * hh],
            [-0.92 * hw, -0.10 * hh], [-hw, 0.72 * hh],
        ], dtype=np.float64))
    if sh == "rect_chamfer":
        c = 0.22 * min(hw, hh)
        return _ensure_ccw(np.array([
            [-hw + c, -hh], [hw - c, -hh], [hw, -hh + c], [hw, hh - c],
            [hw - c, hh], [-hw + c, hh], [-hw, hh - c], [-hw, -hh + c],
        ], dtype=np.float64))
    if sh == "diamond":
        return _ensure_ccw(np.array([[0.0, hh], [-hw, 0.0], [0.0, -hh], [hw, 0.0]], dtype=np.float64))
    if sh == "round":
        ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
        return _ensure_ccw(np.column_stack([hw * np.cos(ang), hh * np.sin(ang)]))
    raise ValueError(f"Unknown badge shape '{shape}'")


def make_chamfered_faction_badge(
    w_mm: float = 46.0,
    h_mm: float = 46.0,
    shape: str = "hex",
    z_thick: float = 5.4,
    recess_depth: float = 1.6,
    emblem_style: str = "chevron",
    numeral_text: str = "",
    mount: str = "brooch_magnet",
) -> mf.Manifold:
    """
    Crisp chamfered outer faction badge (`hex`, `oct`, `shield`, `rect_chamfer`,
    `diamond`, `round`) with deep recessed paint bay, corner micro-rivets,
    proud beveled raised emblem (`chevron`, `star`, `cross`, `gear`, `bars`,
    `numeral` [using `build123d` extruded geometric text for `"33"`, `"01"`..`"13"`!],
    `blank`), and genuine zero-support rear cosplay mounts!
    """
    W, H = float(w_mm), float(h_mm)
    Z = max(4.2, float(z_thick))
    # Clamp recess depth safely so rear mount pockets NEVER pierce bay floor
    rec = min(float(recess_depth), Z - 3.2) if mount != "none" else min(float(recess_depth), Z - 1.8)
    rec = max(0.8, rec)
    z_floor = Z - rec

    outer = _badge_shape_poly(shape, W, H)
    rim_w = max(3.0, 0.115 * min(W, H))
    bevel_in = min(1.5, 0.36 * rim_w)
    inner_bay = _offset_polygon_inward(outer, rim_w)

    # Outer chamfered plaque + sunken recessed enamel bay
    plaque = _beveled_poly(outer, z_thick=Z, bevel=bevel_in, bot_bevel=0.35, name="badge_plaque")
    bay_top = _offset_polygon_inward(outer, max(1.4, rim_w - 0.85))
    c = outer.mean(axis=0)
    bay_cut = make_prism_from_rings(
        rings_xy=[inner_bay, bay_top, bay_top],
        rings_z=[z_floor, Z + 0.1, Z + 2.5],
        close_bot_pt=[float(c[0]), float(c[1]), z_floor],
        close_top_pt=[float(c[0]), float(c[1]), Z + 2.5],
        name="badge_bay_cut",
    )
    body = plaque - bay_cut

    # Subtle decorative bezel corner rivets on outer rim
    n_riv = min(len(outer), 8)
    step_r = max(1, len(outer) // n_riv)
    rim_mid = _offset_polygon_inward(outer, 0.52 * rim_w)
    rivets = [
        make_domed_bead_mm(float(rim_mid[i, 0]), float(rim_mid[i, 1]), 1.35, 1.35, z_base=z_floor, z_foot=Z - 0.3, z_peak=Z + 0.55, n_ang=16, n_rad=5)
        for i in range(0, len(outer), step_r)
    ]

    # Raised crisp emblem centered in bay (rising cleanly from z_floor - 0.4 up to Z + 0.35!)
    em = emblem_style.lower().strip()
    em_parts: list[mf.Manifold] = []
    scale_r = 0.34 * min(W, H)
    z_em_top = Z + 0.45

    if em == "chevron":
        # Stacked twin military rank chevrons with sharp beveled crests
        for y_off in (-0.28 * scale_r, 0.24 * scale_r):
            c_pts = np.array([
                [0.0, y_off + 0.52 * scale_r],
                [-0.86 * scale_r, y_off - 0.08 * scale_r],
                [-0.86 * scale_r, y_off - 0.40 * scale_r],
                [0.0, y_off + 0.20 * scale_r],
                [0.86 * scale_r, y_off - 0.40 * scale_r],
                [0.86 * scale_r, y_off - 0.08 * scale_r],
            ], dtype=np.float64)
            em_parts.append(_beveled_poly(c_pts, z_thick=z_em_top - (z_floor - 0.4), bevel=0.55, z_base=z_floor - 0.4, bot_bevel=0.0, name="em_chev"))

    elif em == "star":
        em_parts.append(
            make_radial_star_mm(
                0.0, 0.0, n_points=5, r_outer_even=0.95 * scale_r, r_outer_odd=0.95 * scale_r, r_valley=0.40 * scale_r,
                z_base=z_floor - 0.4, z_skirt=z_floor + 0.6, z_valley=Z - 0.1, z_apex=Z + 1.1, phase_deg=90.0,
            )
        )

    elif em == "cross":
        arm_l = 0.88 * scale_r
        arm_w = 0.30 * scale_r
        c_pts = np.array([
            [-arm_w, arm_l], [arm_w, arm_l], [arm_w, arm_w], [arm_l, arm_w],
            [arm_l, -arm_w], [arm_w, -arm_w], [arm_w, -arm_l], [-arm_w, -arm_l],
            [-arm_w, -arm_w], [-arm_l, -arm_w], [-arm_l, arm_w], [-arm_w, arm_w],
        ], dtype=np.float64)
        em_parts.append(_beveled_poly(c_pts, z_thick=z_em_top - (z_floor - 0.4), bevel=0.6, z_base=z_floor - 0.4, bot_bevel=0.0, name="em_cross"))
        em_parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 0.24 * scale_r, 0.24 * scale_r, z_base=z_floor, z_girdle=Z + 0.1, z_apex=Z + 1.1))

    elif em == "gear":
        g_poly = _gear_polygon(10, 0.68 * scale_r, 0.94 * scale_r, tooth_frac=0.46)
        gear = _beveled_poly(g_poly, z_thick=z_em_top - (z_floor - 0.4), bevel=0.45, z_base=z_floor - 0.4, bot_bevel=0.0, name="em_gear")
        hole = mf.Manifold.cylinder(rec + 2.0, 0.34 * scale_r, 0.34 * scale_r, circular_segments=28).translate([0.0, 0.0, z_floor + 0.05])
        hub = make_domed_bead_mm(0.0, 0.0, 0.20 * scale_r, 0.20 * scale_r, z_base=z_floor - 0.3, z_foot=Z - 0.2, z_peak=Z + 0.8, n_ang=22, n_rad=7)
        em_parts.append((gear - hole) + hub)

    elif em == "bars":
        for idx, offset in enumerate((-0.44 * scale_r, 0.0, 0.44 * scale_r)):
            bar = _chamfered_box(1.38 * scale_r, 0.26 * scale_r, z_em_top - (z_floor - 0.4), bevel=0.4, cx=0.0, cy=offset, z0=z_floor - 0.4)
            em_parts.append(bar.rotate([0.0, 0.0, -28.0]))

    elif em == "numeral":
        txt_str = numeral_text.strip() if numeral_text.strip() else "33"
        # Crisp extruded geometric text via build123d.Text!
        font_sz = min(0.56 * H, 0.90 * W / max(len(txt_str), 1.4))
        font_sz = max(7.0, min(font_sz, 26.0))
        ex_h = (z_em_top - z_floor) + 0.45
        txt_shape = bd.extrude(
            bd.Text(txt_str, font_size=font_sz, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)),
            ex_h,
        )
        txt_m = _bd_to_manifold(txt_shape, tol=0.04, ang_tol=0.14, name=f"badge_text_{txt_str}")
        tbb = txt_m.bounding_box()
        # Center accurately & clamp inside inner bay
        tw = tbb[3] - tbb[0]
        th = tbb[4] - tbb[1]
        max_w = 0.62 * W
        max_h = 0.56 * H
        sc = min(1.0, max_w / max(tw, 1.0), max_h / max(th, 1.0))
        txt_m = txt_m.translate([-0.5 * (tbb[0] + tbb[3]), -0.5 * (tbb[1] + tbb[4]), -tbb[2]])
        if sc < 1.0:
            txt_m = txt_m.scale([sc, sc, 1.0])
        em_parts.append(txt_m.translate([0.0, 0.0, z_floor - 0.35]))
        # Subtle upper/lower tactical rule bars framing the numeral cleanly inside inner bay
        bar_y = min(0.32 * H - 1.0, 0.5 * th * sc + 2.6)
        if bar_y < 0.34 * H:
            em_parts.append(_chamfered_box(0.32 * W, 1.6, ex_h * 0.72, bevel=0.32, cx=0.0, cy=bar_y, z0=z_floor - 0.35))
            em_parts.append(_chamfered_box(0.32 * W, 1.6, ex_h * 0.72, bevel=0.32, cx=0.0, cy=-bar_y, z0=z_floor - 0.35))

    elif em == "blank":
        # Crisp subtle inner step border inside enamel bay
        step_o = _offset_polygon_inward(inner_bay, 1.6)
        step_i = _offset_polygon_inward(inner_bay, 3.2)
        if len(step_o) == len(step_i):
            em_parts.append(
                make_beveled_frame_ring(
                    step_o, 0.5 * (step_o + step_i), step_i,
                    z_base=z_floor - 0.4, z_outer_lip=z_floor + 0.25, z_ridge=z_floor + 0.75, z_inner_lip=z_floor + 0.25, name="blank_step"
                )
            )
    else:
        raise ValueError(f"Unknown emblem_style '{emblem_style}'")

    full = clip_flat_back(union_all([body] + rivets + em_parts), z_min=0.0)
    full = _apply_safe_rear_mount(full, mount=mount, w_mm=W, h_mm=H, z_floor_avail=z_floor, cy_hint=0.0)
    if full.num_tri() < 360:
        full = full.refine_to_length(2.5)
    return _ground_manifold(full, center_xy=True)


# ---------------------------------------------------------------------------
# 3. Ergonomic Curved Respirators, Cyber Visors & Goggles/Glasses
# ---------------------------------------------------------------------------
def make_curved_respirator_or_visor(
    style: str = "respirator",
    arc_w_mm: float = 152.0,
    h_mm: float = 64.0,
    r_horiz: float = 79.0,
    r_vert: float | None = 132.0,
    with_canisters: bool = False,
    with_rig: bool = True,
) -> mf.Manifold:
    """
    Ergonomically mannequin-curved face hardware (`IPD = 64 mm` -> `X = ±32 mm`,
    fitted to `Adult_Cosplay_Head_Mannequin_mm.stl`):
      - `respirator`: angular chin-to-nose armor carapace, louvered breather grille,
        optional twin chamfered side filter canisters (`with_canisters=True`).
      - `cyber_visor`: sleek wraparound sci-fi shield frame with stepped brow armor.
      - `biker_goggles`: twin circular riveted goggle barrels at IPD = 64 mm.
      - `hex_glasses`: double-beveled hexagonal cosplay frames at IPD = 64 mm.
      - `round_glasses`: classic beveled circular frames + keyhole nose bridge at IPD = 64 mm.
    Includes pre-slotted `14 mm` underside elastic bridges (`with_rig=True`).
    """
    st = style.lower().strip()
    hw = 0.5 * float(arc_w_mm)
    hh = 0.5 * float(h_mm)
    bridge_xy: list[tuple[float, float]] = []

    if st == "respirator":
        # Angular lower-face tactical respirator carapace (Viper / Pyro / Cyberpunk)
        outer = _subdivide_polygon(_ensure_ccw(np.array([
            [0.0, hh], [0.22 * hw, 0.88 * hh], [0.62 * hw, 0.62 * hh], [hw, 0.25 * hh],
            [0.92 * hw, -0.45 * hh], [0.55 * hw, -0.84 * hh], [0.24 * hw, -hh],
            [-0.24 * hw, -hh], [-0.55 * hw, -0.84 * hh], [-0.92 * hw, -0.45 * hh],
            [-hw, 0.25 * hh], [-0.62 * hw, 0.62 * hh], [-0.22 * hw, 0.88 * hh],
        ], dtype=np.float64)), max_edge=2.6)
        carapace = _beveled_poly(outer, z_thick=5.6, bevel=1.8, bot_bevel=0.5, center_peak_add=0.6, name="resp_shell")

        # Forward-projecting chamfered central breather snout
        snout_o = np.array([
            [-14.5, 0.66 * hh], [14.5, 0.66 * hh], [24.0, 0.08 * hh], [21.0, -0.70 * hh],
            [11.0, -0.86 * hh], [-11.0, -0.86 * hh], [-21.0, -0.70 * hh], [-24.0, 0.08 * hh],
        ], dtype=np.float64)
        snout_m = snout_o * 0.78
        snout_t = snout_o * 0.62
        snout = make_prism_from_rings(
            rings_xy=[snout_o, snout_o, snout_m, snout_t],
            rings_z=[0.0, 4.8, 10.6, 13.8],
            close_bot_pt=[0.0, -0.1 * hh, 0.0],
            close_top_pt=[0.0, -0.1 * hh, 14.0],
            name="resp_snout",
        )
        # 5 crisp louvered breather intake vent slots cut into the front snout face!
        vents = []
        for vy in np.linspace(-0.56 * hh, 0.34 * hh, 5):
            vw = 24.0 - 0.16 * abs(vy)
            vents.append(_chamfered_box(vw, 2.8, 5.2, bevel=0.45, cx=0.0, cy=float(vy), z0=10.6))
        # Central vertical divider bar across grille for realistic dual-intake look
        div_bar = _chamfered_box(3.4, 1.15 * hh, 14.2, bevel=0.55, cx=0.0, cy=-0.10 * hh, z0=1.0)
        # Cheek armor bevel plates & hex bolts
        cheek_r = _beveled_poly(
            np.array([[22.0, 0.38 * hh], [0.76 * hw, 0.26 * hh], [0.72 * hw, -0.42 * hh], [22.0, -0.56 * hh]], dtype=np.float64),
            z_thick=8.0, bevel=1.4, z_base=0.0, name="resp_cheek",
        )
        bolts = union_all([
            _hex_bolt_boss(sx * 0.62 * hw, sy, 2.3, 4.0, 8.6)
            for sx in (-1.0, 1.0) for sy in (0.12 * hh, -0.26 * hh)
        ])
        parts = [carapace, (snout - union_all(vents)) + div_bar, mirror_x_union(cheek_r), bolts]

        if with_canisters:
            # Twin chamfered cylindrical filter canisters with fluted intake ribs!
            can_x = 0.56 * hw
            can_y = -0.16 * hh
            can_r = 15.5
            can_h = 15.5
            # Multi-stepped chamfered cylinder + fluted radial louver vents on top
            can_prof = np.array([
                [0.0, 2.0], [can_r, 2.0], [can_r, 4.5], [can_r + 1.4, 5.8], [can_r + 1.4, 8.2],
                [can_r, 9.4], [can_r, can_h - 1.8], [can_r - 1.8, can_h], [0.0, can_h],
            ], dtype=np.float64)
            can_body = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(can_prof)]), circular_segments=36)
            # Fluted intake grooves around top face
            can_cuts = []
            for k in range(8):
                ang = k * 45.0
                can_cuts.append(mf.Manifold.cube([can_r * 0.72, 2.2, 3.4], center=False).translate([3.5, -1.1, can_h - 2.2]).rotate([0.0, 0.0, ang]))
            can_cap = make_domed_bead_mm(0.0, 0.0, 4.2, 4.2, z_base=can_h - 3.0, z_foot=can_h - 0.4, z_peak=can_h + 1.4, n_ang=24, n_rad=7)
            can_r_full = ((can_body - union_all(can_cuts)) + can_cap).rotate([0.0, 16.0, 0.0]).translate([can_x, can_y, 2.0])
            parts.append(mirror_x_union(can_r_full))

        flat = clip_flat_back_mm(union_all(parts))
        bridge_xy = [(-0.80 * hw, -0.05 * hh), (0.80 * hw, -0.05 * hh)]

    elif st == "cyber_visor":
        # Sleek wraparound tactical visor (Endfield / Cyberpunk / Trauma Team)
        hh_v = min(hh, 28.0)
        outer = _subdivide_polygon(_ensure_ccw(np.array([
            [0.0, 0.76 * hh_v], [0.32 * hw, 0.92 * hh_v], [0.78 * hw, hh_v], [hw, 0.42 * hh_v],
            [0.94 * hw, -0.58 * hh_v], [0.56 * hw, -0.92 * hh_v], [0.22 * hw, -0.78 * hh_v],
            [0.10 * hw, -0.25 * hh_v], [0.0, -0.10 * hh_v],
            [-0.10 * hw, -0.25 * hh_v], [-0.22 * hw, -0.78 * hh_v], [-0.56 * hw, -0.92 * hh_v],
            [-0.94 * hw, -0.58 * hh_v], [-hw, 0.42 * hh_v], [-0.78 * hw, hh_v], [-0.32 * hw, 0.92 * hh_v],
        ], dtype=np.float64)), max_edge=2.4)
        base = _beveled_poly(outer, z_thick=5.8, bevel=1.5, bot_bevel=0.45, name="visor_base")
        # Raised stepped brow armor hood bar + recessed optical slit V-groove
        brow = _chamfered_box(1.56 * hw, 8.2, 4.0, bevel=1.0, cx=0.0, cy=0.72 * hh_v, z0=4.0)
        # Optical sight V-groove recessed lens bay (100% solid FDM painted visor with crisp lens border!)
        lens_o = _subdivide_polygon(_ensure_ccw(np.array([
            [0.0, 0.34 * hh_v], [0.68 * hw, 0.44 * hh_v], [0.78 * hw, -0.28 * hh_v],
            [0.44 * hw, -0.58 * hh_v], [0.16 * hw, -0.40 * hh_v], [0.0, 0.02 * hh_v],
            [-0.16 * hw, -0.40 * hh_v], [-0.44 * hw, -0.58 * hh_v], [-0.78 * hw, -0.28 * hh_v],
            [-0.68 * hw, 0.44 * hh_v],
        ], dtype=np.float64)), max_edge=2.5)
        lens_cut = _beveled_poly(lens_o, z_thick=2.6, bevel=0.65, z_base=4.2, bot_bevel=0.0, name="visor_lens_bay")
        hinges = union_all([
            _hex_bolt_boss(sx * 0.84 * hw, 0.15 * hh_v, 2.8, 3.0, 7.2) for sx in (-1.0, 1.0)
        ])
        flat = clip_flat_back_mm((base + brow - lens_cut) + hinges)
        bridge_xy = [(-0.84 * hw, -0.05 * hh_v), (0.84 * hw, -0.05 * hh_v)]

    elif st in ("biker_goggles", "hex_glasses", "round_glasses"):
        # Twin open lens barrels/frames strictly centered at IPD = 64 mm (X = ±32.0 mm)!
        ipd_half = 32.0
        parts_g: list[mf.Manifold] = []

        if st == "biker_goggles":
            r_in = 19.5
            r_out = 26.8
            z_cup = 13.5
            # Deep stepped circular goggle barrel with knurled rim & 4 rivets
            prof_g = np.array([
                [r_in, 0.0], [r_out, 0.0], [r_out, 5.2], [r_out + 1.4, 6.6],
                [r_out + 1.4, z_cup - 2.0], [r_out - 0.8, z_cup], [r_in + 1.2, z_cup],
                [r_in, z_cup - 1.2],
            ], dtype=np.float64)
            cup_r = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_g)]), circular_segments=48).translate([ipd_half, 0.0, 0.0])
            rivs_r = union_all([
                make_domed_bead_mm(
                    ipd_half + (r_out - 1.5) * math.cos(math.radians(a)),
                    (r_out - 1.5) * math.sin(math.radians(a)),
                    1.9, 1.9, z_base=z_cup - 2.0, z_foot=z_cup - 0.3, z_peak=z_cup + 1.2, n_ang=16, n_rad=6,
                )
                for a in (45.0, 135.0, 225.0, 315.0)
            ])
            # Temple strap anchor wings extending to ±hw
            wing_r = _chamfered_box(max(18.0, hw - (ipd_half + r_out - 4.0)), 22.0, 6.2, bevel=1.1, cx=0.5 * (ipd_half + r_out - 2.0 + hw), cy=0.0, z0=0.0)
            parts_g.append(mirror_x_union(cup_r + rivs_r + wing_r))
            # Arched riveted nose bridge tying L & R barrels cleanly
            nose = _chamfered_box(26.0, 11.0, 7.6, bevel=1.3, cx=0.0, cy=6.0, z0=0.0)
            nose_riv = make_domed_bead_mm(0.0, 6.0, 2.4, 2.4, z_base=4.0, z_foot=7.0, z_peak=8.8, n_ang=20, n_rad=7)
            parts_g.extend([nose, nose_riv])
            bridge_xy = [(-min(hw - 7.5, ipd_half + r_out + 5.0), 0.0), (min(hw - 7.5, ipd_half + r_out + 5.0), 0.0)]

        elif st == "hex_glasses":
            # Crisp double-beveled hexagonal frames centered at X = ±32 mm (Chamber / Aventurine)
            ang = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
            rx_o, ry_o = 24.5, 20.0
            o_hex = np.column_stack([ipd_half + rx_o * np.cos(ang), ry_o * np.sin(ang)])
            i_hex = np.column_stack([ipd_half + (rx_o - 5.2) * np.cos(ang), (ry_o - 4.8) * np.sin(ang)])
            m_hex = 0.5 * (o_hex + i_hex)
            frame_r = make_beveled_frame_ring(o_hex, m_hex, i_hex, z_base=0.0, z_outer_lip=2.2, z_ridge=5.8, z_inner_lip=2.2, name="hex_frame")
            wing_r = _chamfered_box(max(18.0, hw - (ipd_half + rx_o - 4.0)), 14.5, 5.2, bevel=0.9, cx=0.5 * (ipd_half + rx_o - 2.0 + hw), cy=3.5, z0=0.0)
            stud_r = make_faceted_diamond_gem_mm(ipd_half + rx_o - 0.5, 3.5, 3.2, 4.4, z_base=0.0, z_girdle=4.4, z_apex=6.6)
            parts_g.append(mirror_x_union(frame_r + wing_r + stud_r))
            # Sculpted double nose bridge overlapping solidly into L/R hex rims
            parts_g.append(_chamfered_box(34.0, 4.8, 5.2, bevel=0.8, cx=0.0, cy=7.0, z0=0.0))
            parts_g.append(_chamfered_box(24.0, 3.8, 4.6, bevel=0.7, cx=0.0, cy=0.5, z0=0.0))
            parts_g.append(make_faceted_diamond_gem_mm(0.0, 7.0, 2.8, 3.6, z_base=2.0, z_girdle=4.8, z_apex=6.8))
            bridge_xy = [(-min(hw - 7.5, ipd_half + rx_o + 4.5), 3.5), (min(hw - 7.5, ipd_half + rx_o + 4.5), 3.5)]

        else:  # round_glasses
            # Classic beveled round cosplay frames at IPD = 64 mm (Killjoy / Kafka)
            ang = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
            r_o, r_i = 23.0, 18.0
            o_c = np.column_stack([ipd_half + r_o * np.cos(ang), r_o * np.sin(ang)])
            i_c = np.column_stack([ipd_half + r_i * np.cos(ang), r_i * np.sin(ang)])
            m_c = 0.5 * (o_c + i_c)
            frame_r = make_beveled_frame_ring(o_c, m_c, i_c, z_base=0.0, z_outer_lip=2.2, z_ridge=5.6, z_inner_lip=2.2, name="rnd_frame")
            wing_r = _chamfered_box(max(18.0, hw - (ipd_half + r_o - 4.0)), 14.5, 5.0, bevel=0.85, cx=0.5 * (ipd_half + r_o - 2.0 + hw), cy=2.0, z0=0.0)
            riv_r = make_domed_bead_mm(ipd_half + r_o + 1.5, 2.0, 2.2, 2.2, z_base=2.0, z_foot=4.6, z_peak=6.2, n_ang=20, n_rad=7)
            parts_g.append(mirror_x_union(frame_r + wing_r + riv_r))
            # Keyhole arched nose bridge
            parts_g.append(_chamfered_box(24.0, 5.2, 5.0, bevel=0.85, cx=0.0, cy=4.5, z0=0.0))
            bridge_xy = [(-min(hw - 7.5, ipd_half + r_o + 4.5), 2.0), (min(hw - 7.5, ipd_half + r_o + 4.5), 2.0)]

        flat = clip_flat_back_mm(union_all(parts_g))
    else:
        raise ValueError(f"Unknown visor/respirator style '{style}'")

    if with_rig and bridge_xy:
        brs = [
            _make_clean_underside_bridge(cx, cy, tun_w=14.0, tun_h=3.0, length=10.5, axis="y", base_embed=1.5)
            for (cx, cy) in bridge_xy
        ]
        flat = union_all([flat] + brs)

    return apply_mw99_dome_wrap(flat, r_horiz=r_horiz, r_vert=r_vert, bridges=None, max_edge_mm=2.2)


# ---------------------------------------------------------------------------
# 4. Cyberpunk Sandevistan Modular Spine Link
# ---------------------------------------------------------------------------
def make_sandevistan_spine_link(
    w_mm: float = 78.0,
    h_mm: float = 34.0,
    z_thick: float = 11.5,
    is_end_cap: bool = False,
    mount: str = "magnet_stitch",
) -> mf.Manifold:
    """
    Beveled Cyberpunk 2077 / Edgerunners cybernetic Sandevistan vertebra housing:
      - Swept chamfered lateral wing armor shell (`build123d`)
      - Proud central dorsal spine crest with mechanical alignment notches
      - Twin recessed coolant-fin channels (4 chamfered heatsink fins per side!)
      - Interlocking articulation tongue & cradle (or tapered neural end-cap)
      - Twin flush `Ø8.2 mm` magnet pockets + twin zero-support stitch tunnels!
    """
    W, H, Z = float(w_mm), float(h_mm), max(8.5, float(z_thick))
    hw, hh = 0.5 * W, 0.5 * H

    # Swept vertebra silhouette built in build123d with clean top & bottom chamfers!
    pts = [
        (-0.28 * hw, hh), (0.28 * hw, hh),
        (0.56 * hw, 0.72 * hh), (hw, 0.34 * hh),
        (0.92 * hw, -0.42 * hh), (0.50 * hw, -0.84 * hh),
        (0.24 * hw, -hh), (-0.24 * hw, -hh),
        (-0.50 * hw, -0.84 * hh), (-0.92 * hw, -0.42 * hh),
        (-hw, 0.34 * hh), (-0.56 * hw, 0.72 * hh),
    ]
    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*pts, align=None)
        bd.extrude(amount=Z * 0.80)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - Z * 0.80) < 0.05), length=1.6)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.55)
        except Exception:
            pass
    base = _bd_to_manifold(bp, tol=0.04, ang_tol=0.12, name="sandy_base")

    # Raised central dorsal spine ridge carapace peaking at Z
    ridge_pts = np.array([
        [-0.22 * hw, 0.88 * hh], [0.22 * hw, 0.88 * hh], [0.28 * hw, 0.10 * hh],
        [0.20 * hw, -0.88 * hh], [-0.20 * hw, -0.88 * hh], [-0.28 * hw, 0.10 * hh],
    ], dtype=np.float64)
    ridge = _beveled_poly(ridge_pts, z_thick=Z, bevel=1.8, z_base=0.0, bot_bevel=0.0, center_peak_add=0.45, name="sandy_ridge")

    # Twin recessed coolant-fin channels flanking the spine ridge
    chan_x = 0.56 * hw
    chan_w = 0.34 * hw
    chan_h = 0.82 * hh
    chan_r = _chamfered_box(chan_w, chan_h, 4.2, bevel=0.6, cx=chan_x, cy=-0.04 * hh, z0=Z * 0.80 - 3.0)
    # 4 crisp chamfered heat-sink cooling fins standing inside each coolant channel!
    fins_r = union_all([
        _chamfered_box(chan_w - 2.6, 2.0, 3.2, bevel=0.35, cx=chan_x, cy=float(fy), z0=Z * 0.80 - 3.4)
        for fy in np.linspace(-0.34 * hh, 0.26 * hh, 4)
    ])
    # Corner socket-head hex bolts on outer wing flanks + 3 dorsal neural indicator pips along spine ridge
    bolts = union_all([
        _hex_bolt_boss(sx * 0.80 * hw, sy, 2.3, Z * 0.45, Z * 0.82)
        for sx in (-1.0, 1.0) for sy in (0.14 * hh, -0.26 * hh)
    ])
    pips = union_all([
        make_domed_bead_mm(0.0, float(py), 2.1, 2.1, z_base=Z - 2.0, z_foot=Z - 0.3, z_peak=Z + 0.95, n_ang=20, n_rad=7)
        for py in (-0.42 * hh, 0.0, 0.42 * hh)
    ])

    body = (base + ridge - mirror_x_union(chan_r)) + mirror_x_union(fins_r) + bolts + pips

    # Interlocking articulation tabs (or sleek neural end-cap crown!)
    if not is_end_cap:
        # Protruding top articulation tongue (+Y) & matching recessed cradle notch at bottom (-Y)
        tongue = _chamfered_box(0.32 * hw, 8.5, 0.52 * Z, bevel=0.85, cx=0.0, cy=hh + 2.8, z0=0.0)
        pin_boss = make_domed_bead_mm(0.0, hh + 3.6, 2.4, 2.4, z_base=0.0, z_foot=0.48 * Z, z_peak=0.62 * Z, n_ang=20, n_rad=6)
        cradle = mf.Manifold.cube([0.34 * hw + 0.6, 7.6, 0.54 * Z + 1.0], center=False).translate([-(0.17 * hw + 0.3), -hh - 0.8, -0.4])
        body = (body + tongue + pin_boss) - cradle
    else:
        # Terminal cervical neural socket crown with twin cable-port bosses
        cap_pts = np.array([
            [-0.24 * hw, hh - 2.0], [0.24 * hw, hh - 2.0], [0.16 * hw, hh + 8.5], [-0.16 * hw, hh + 8.5]
        ], dtype=np.float64)
        cap = _beveled_poly(cap_pts, z_thick=0.72 * Z, bevel=1.1, z_base=0.0, name="sandy_endcap")
        ports = mirror_x_union(
            mf.Manifold.cylinder(4.8, 3.0, 2.4, circular_segments=22).rotate([-90.0, 0.0, 0.0]).translate([0.14 * hw, hh + 5.0, 0.42 * Z])
        )
        body = body + cap + ports

    body = clip_flat_back(body, z_min=0.0)
    body = _apply_safe_rear_mount(body, mount=mount, w_mm=W, h_mm=H, z_floor_avail=Z * 0.55, cy_hint=0.0)
    return _ground_manifold(body, center_xy=True)


# ---------------------------------------------------------------------------
# 5. Pocket Watch & Ornate Clock Dials
# ---------------------------------------------------------------------------
def make_pocket_watch_or_clock_dial(
    dia_mm: float = 54.0,
    z_thick: float = 9.0,
    style: str = "roman_gear",
    include_hands: bool = True,
    with_top_bail: bool = True,
    mount: str = "magnet",
) -> mf.Manifold:
    """
    Museum-grade timepiece & clockwork dial (`roman_gear`, `dante_flame`,
    `expedition_fob`, `chrono_tech`) with stepped bezel, 12 hour markers,
    exposed toothed clockwork gear ring, sculpted hands, onion crown-winder
    + reinforced top bail, and flush rear magnet pocket.
    """
    D = float(dia_mm)
    R = 0.5 * D
    Z = max(6.4, float(z_thick))
    st = style.lower().strip()
    z_dial = max(3.6, Z - 3.2)

    parts: list[mf.Manifold] = []

    if st == "chrono_tech":
        # Chamfered octagonal tactical chronograph bezel
        ang8 = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False) + math.pi / 8.0
        oct_o = np.column_stack([R * np.cos(ang8), R * np.sin(ang8)])
        case = _beveled_poly(oct_o, z_thick=Z, bevel=1.8, bot_bevel=0.45, name="chrono_case")
        # Twin side chronograph pusher buttons at ±32 deg from +Y (deeply embedded into octagonal bevel!)
        for sgn in (-1.0, 1.0):
            a = math.radians(90.0 + sgn * 32.0)
            push = _chamfered_box(6.4, 8.6, 5.2, bevel=0.7, cx=0.0, cy=0.0, z0=0.4).rotate([0.0, 0.0, sgn * 32.0]).translate([(0.92 * R) * math.cos(a), (0.92 * R) * math.sin(a), 0.0])
            parts.append(push)
        for k in (1, 3, 5, 7):
            a = ang8[k]
            parts.append(_hex_bolt_boss(0.86 * R * math.cos(a), 0.86 * R * math.sin(a), 2.1, z_dial, Z + 0.3))
    else:
        # Multi-stepped circular turned watch case (revolved profile -> silky smooth!)
        prof_case = np.array([
            [0.0, 0.0], [R - 0.5, 0.0], [R, 0.6], [R, Z - 2.6],
            [R + 0.5, Z - 2.0], [R + 0.5, Z - 1.1], [R - 1.4, Z],
            [0.79 * R, Z], [0.75 * R, z_dial], [0.0, z_dial],
        ], dtype=np.float64)
        case = mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_case)]), circular_segments=64)

    if st == "chrono_tech":
        # Cut recessed circular watch dial bay inside octagonal case
        dial_cut = mf.Manifold.cylinder(Z - z_dial + 2.0, 0.76 * R, 0.80 * R, circular_segments=56).translate([0.0, 0.0, z_dial])
        case = case - dial_cut

    parts.append(case)

    # Style-specific outer bezel ornamentation
    if st == "dante_flame":
        # Iconic Limbus Company Dante 12-flame jagged sculpted sunburst bezel!
        for k in range(12):
            deg = k * 30.0
            r_tip = (1.28 if k % 2 == 0 else 1.17) * R
            flame_pts = np.array([
                [0.88 * R, -3.8], [1.04 * R, -2.4], [r_tip, 0.8],
                [1.06 * R, 2.8], [0.88 * R, 3.6],
            ], dtype=np.float64)
            fl = _beveled_poly(flame_pts, z_thick=Z - 0.6, bevel=0.85, z_base=0.0, bot_bevel=0.25, center_peak_add=0.6, name="dante_flame").rotate([0.0, 0.0, deg])
            parts.append(fl)

    elif st == "expedition_fob":
        # Belle Epoque gilded scalloped bezel + 12 domed pearl studs!
        for k in range(12):
            a = math.radians(k * 30.0)
            parts.append(make_domed_bead_mm(0.89 * R * math.cos(a), 0.89 * R * math.sin(a), 2.1, 2.1, z_base=z_dial, z_foot=Z - 0.4, z_peak=Z + 1.0, n_ang=18, n_rad=6))

    # Exposed toothed clockwork gear ring peeking inside recessed dial bay!
    n_teeth = 16 if st != "dante_flame" else 12
    gear_o = _gear_polygon(n_teeth, 0.44 * R, 0.54 * R, tooth_frac=0.44)
    gear_solid = _beveled_poly(gear_o, z_thick=1.65, bevel=0.35, z_base=z_dial - 0.3, bot_bevel=0.0, name="clock_gear")
    gear_hole = mf.Manifold.cylinder(3.0, 0.30 * R, 0.30 * R, circular_segments=32).translate([0.0, 0.0, z_dial - 0.5])
    spokes = union_all([
        _chamfered_box(0.84 * R, 2.0, 1.45, bevel=0.3, cx=0.0, cy=0.0, z0=z_dial - 0.2).rotate([0.0, 0.0, k * 45.0])
        for k in range(4)
    ])
    parts.append((gear_solid - gear_hole) + spokes)

    # 12 crisp radial hour markers around chapter ring
    for k in range(12):
        deg = k * 30.0
        is_card = (k % 3 == 0)
        mk_l = (0.19 if is_card else 0.13) * R
        mk_w = (2.5 if is_card else 1.55) * (D / 54.0)
        r_mid = 0.65 * R
        a = math.radians(deg)
        if st == "dante_flame":
            # Sharp gothic dagger hour spikes pointing inward
            sp_pts = np.array([[0.74 * R, -0.55 * mk_w], [0.74 * R, 0.55 * mk_w], [0.53 * R if is_card else 0.58 * R, 0.0]], dtype=np.float64)
            mk = _beveled_poly(sp_pts, z_thick=2.0, bevel=0.35, z_base=z_dial - 0.25, bot_bevel=0.0, name="hr_spike").rotate([0.0, 0.0, deg])
        else:
            mk = _chamfered_box(mk_l, mk_w, 1.95, bevel=0.32, cx=r_mid, cy=0.0, z0=z_dial - 0.25).rotate([0.0, 0.0, deg])
        parts.append(mk)

    # Sculpted faceted watch hands (classic 10:10 aesthetic!) + domed center pinion boss
    if include_hands:
        z_hand = z_dial + 1.15
        # Minute hand (~2 o'clock / +30 deg)
        min_pts = np.array([[-3.0, -1.3], [0.64 * R, -0.45], [0.64 * R, 0.45], [-3.0, 1.3]], dtype=np.float64)
        min_hand = _beveled_poly(min_pts, z_thick=1.65, bevel=0.45, z_base=z_hand, bot_bevel=0.0, center_peak_add=0.35, name="min_hand").rotate([0.0, 0.0, 30.0])
        # Hour hand (~10 o'clock / +150 deg)
        hr_pts = np.array([[-3.2, -1.7], [0.46 * R, -0.55], [0.46 * R, 0.55], [-3.2, 1.7]], dtype=np.float64)
        hr_hand = _beveled_poly(hr_pts, z_thick=1.85, bevel=0.50, z_base=z_hand + 0.15, bot_bevel=0.0, center_peak_add=0.35, name="hr_hand").rotate([0.0, 0.0, 150.0])
        pinion = make_domed_bead_mm(0.0, 0.0, 3.6, 3.6, z_base=z_dial - 0.3, z_foot=z_hand + 1.5, z_peak=Z + 0.85, n_ang=24, n_rad=8)
        parts.extend([min_hand, hr_hand, pinion])

    # Fluted onion crown-winder neck + sturdy top chain bail at +Y!
    if with_top_bail:
        if st == "dante_flame":
            y_neck = 1.12 * R
        elif st == "chrono_tech":
            y_neck = 0.86 * R
        else:
            y_neck = R - 1.2
        neck = _chamfered_box(7.8, 9.0, Z * 0.72, bevel=0.9, cx=0.0, cy=y_neck + 2.8, z0=0.0)
        crown = mf.Manifold.cylinder(Z * 0.78, 4.8, 4.4, circular_segments=24).translate([0.0, y_neck + 7.0, 0.0])
        bail = make_jump_ring_eyelet(0.0, y_neck + 12.0, outer_r=6.4, hole_r=3.2, z_base=0.0, z_top=Z * 0.62, bevel=0.9, n_seg=40)
        parts.extend([neck, crown, bail])

    watch = clip_flat_back(union_all(parts), z_min=0.0)
    watch = _apply_safe_rear_mount(watch, mount=mount, w_mm=D, h_mm=D, z_floor_avail=z_dial, cy_hint=0.0)
    return _ground_manifold(watch, center_xy=True)


# ---------------------------------------------------------------------------
# 6. Tactical Cosplay ID Card / Lanyard Holder (CR80 54x86 mm)
# ---------------------------------------------------------------------------
def make_tactical_id_card_holder(
    card_w_mm: float = 54.0,
    card_h_mm: float = 86.0,
    orientation: str = "vertical",
    bevel_style: str = "hex_tech",
) -> mf.Manifold:
    """
    Support-free chamfered tactical cosplay ID / Schale / LCB lanyard card frame:
      - Fits standard CR80 `card_w_mm × card_h_mm` (`vertical` or `horizontal`)
      - Top reinforced lanyard slot (`16 × 4.2 mm` beveled oval)
      - Recessed precision card display bay with 45-deg beveled window rim
      - Bottom U-shaped thumb push-out recess + 4 corner hex bolt reliefs!
    """
    cw, ch = float(card_w_mm), float(card_h_mm)
    if orientation.lower().strip() == "horizontal" and cw < ch:
        cw, ch = ch, cw
    elif orientation.lower().strip() == "vertical" and cw > ch:
        cw, ch = ch, cw

    frame_side = 5.8
    header_extra = 12.0  # reinforced top lanyard header
    W = cw + 2.0 * frame_side
    H = ch + 2.0 * frame_side + header_extra
    hw = 0.5 * W
    y_bot = -0.5 * ch - frame_side
    y_top = 0.5 * ch + frame_side + header_extra
    Z = 5.8
    z_back = 2.0  # solid bed-flat backing plate

    st = bevel_style.lower().strip()
    c_corner = 7.5 if st == "hex_tech" else 3.2
    outer_pts = [
        (-hw + c_corner, y_bot), (hw - c_corner, y_bot),
        (hw, y_bot + c_corner), (hw, y_top - c_corner),
        (hw - c_corner, y_top), (-hw + c_corner, y_top),
        (-hw, y_top - c_corner), (-hw, y_bot + c_corner),
    ]

    with bd.BuildPart() as bp:
        with bd.BuildSketch():
            bd.Polygon(*outer_pts, align=None)
        bd.extrude(amount=Z)
        try:
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z - Z) < 0.05), length=1.2)
            bd.chamfer(bp.edges().filter_by(lambda e: abs(e.center().Z) < 0.05), length=0.45)
        except Exception:
            pass
    body = _bd_to_manifold(bp, tol=0.04, ang_tol=0.12, name="id_holder_body")

    # Recessed card bay (+0.8 mm fit tolerance on card_w x card_h) with 45-deg inner bezel flare
    bw, bh = cw + 0.8, ch + 0.8
    hb_w, hb_h = 0.5 * bw, 0.5 * bh
    c_bay = 1.6
    bay_bot = np.array([
        [-hb_w + c_bay, -hb_h], [hb_w - c_bay, -hb_h], [hb_w, -hb_h + c_bay], [hb_w, hb_h - c_bay],
        [hb_w - c_bay, hb_h], [-hb_w + c_bay, hb_h], [-hb_w, hb_h - c_bay], [-hb_w, -hb_h + c_bay],
    ], dtype=np.float64)
    bay_top = _offset_polygon_inward(bay_bot, -1.1)
    bay_cut = make_prism_from_rings(
        rings_xy=[bay_bot, bay_bot, bay_top, bay_top],
        rings_z=[z_back, Z - 1.2, Z + 0.1, Z + 2.0],
        close_bot_pt=[0.0, 0.0, z_back],
        close_top_pt=[0.0, 0.0, Z + 2.0],
        name="id_card_bay",
    )

    # Top beveled lanyard strap slot (16.5 x 4.4 mm)
    y_slot = 0.5 * ch + frame_side + 0.52 * header_extra
    lan_slot = _beveled_slot_cutter(16.5, 4.4, 0.0, Z, flare=0.8, cx=0.0, cy=y_slot)

    # Bottom U-shaped thumb push-out notch (lets user slide out or lift card easily)
    thumb_cyl = mf.Manifold.cylinder(Z + 2.0, 8.8, 9.6, circular_segments=32).translate([0.0, y_bot + 1.8, z_back - 0.1])
    # Also rear thumb push-through slot in center of backplate!
    rear_thumb = _beveled_slot_cutter(14.0, 18.0, 0.0, z_back + 0.5, flare=0.55, cx=0.0, cy=-0.12 * ch)

    cuts = [bay_cut, lan_slot, thumb_cyl, rear_thumb]

    if st == "hex_tech":
        # Tactical side grip serration notches along left & right rails
        for sy in np.linspace(-0.32 * ch, 0.32 * ch, 7):
            cuts.append(mf.Manifold.cube([2.4, 2.2, Z + 2.0], center=True).translate([hw - 0.4, float(sy), 0.5 * Z]))
            cuts.append(mf.Manifold.cube([2.4, 2.2, Z + 2.0], center=True).translate([-hw + 0.4, float(sy), 0.5 * Z]))
        # Twin tactical header chamfer vents flanking lanyard slot
        for sx in (-1.0, 1.0):
            cuts.append(_chamfered_box(9.5, 2.8, 1.8, bevel=0.4, cx=sx * (0.34 * W), cy=y_slot, z0=Z - 1.2))

    # 4 recessed corner hex-bolt relief bosses
    bx_off = hw - 3.6
    bolts = union_all([
        _hex_bolt_boss(sx * bx_off, sy, 2.1, Z - 2.0, Z + 0.4)
        for sx in (-1.0, 1.0) for sy in (y_bot + 4.8, y_top - 4.8)
    ])

    holder = clip_flat_back((body - union_all(cuts)) + bolts, z_min=0.0)
    return _ground_manifold(holder, center_xy=True)


# ---------------------------------------------------------------------------
# 7. Con-Safe Throwing Kunai & Matching Webbing Holster Clip
# ---------------------------------------------------------------------------
def make_kunai_or_holster_clip(
    part: str = "kunai",
    length_mm: float = 185.0,
    webbing_w_mm: float = 25.0,
) -> mf.Manifold:
    """
    - `part="kunai"`: Blunt con-safe (`>= 2.2 mm` rounded safety nose!) faceted
      4-sided diamond throwing kunai with twin fuller channels, chamfered
      crossguard collar, angled bandage-wrapped grip ridges, and heavy beveled
      circular finger ring pommel (`<= 224 mm`).
    - `part="holster_clip"`: Matching chamfered kunai sheath collar + beveled
      `webbing_w_mm` thigh/belt strap mount clip (0 supports!).
    """
    pt = part.lower().strip()

    if pt == "kunai":
        L = min(max(float(length_mm), 120.0), 220.0)
        sc = L / 185.0
        # Layout along Y: pommel ring at bottom (-Y), grip in middle, diamond blade pointing +Y!
        r_ring_out = 18.2 * sc
        r_ring_in = 11.2 * sc
        y_ring = r_ring_out
        y_grip0 = 2.0 * r_ring_out - 3.0 * sc
        y_guard = y_grip0 + 48.0 * sc
        y_shldr = y_guard + 34.0 * sc
        y_tip = L

        # 1. Heavy beveled circular finger ring pommel (bold chamfered ridge for FDM durability!)
        ang_r = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
        ro = np.column_stack([r_ring_out * np.cos(ang_r), y_ring + r_ring_out * np.sin(ang_r)])
        ri = np.column_stack([r_ring_in * np.cos(ang_r), y_ring + r_ring_in * np.sin(ang_r)])
        rm = 0.5 * (ro + ri)
        ring = make_beveled_frame_ring(ro, rm, ri, z_base=0.0, z_outer_lip=2.8, z_ridge=7.8, z_inner_lip=2.8, name="kunai_ring")

        # 2. Grip shaft with 6 tight sculpted angled tsuka-ito bandage wrap ridges
        grip_w = 11.0 * sc
        grip_core = _chamfered_box(grip_w, (y_guard - y_grip0) + 6.0, 7.8, bevel=1.4, cx=0.0, cy=0.5 * (y_grip0 + y_guard), z0=0.0)
        wraps = []
        for wy in np.linspace(y_grip0 + 4.5 * sc, y_guard - 4.5 * sc, 6):
            w_bar = _chamfered_box(grip_w + 1.5, 4.8 * sc, 8.6, bevel=0.95, cx=0.0, cy=0.0, z0=0.0).rotate([0.0, 0.0, 16.0]).translate([0.0, float(wy), 0.0])
            wraps.append(w_bar)
        # Flared chamfered crossguard collar
        guard_pts = np.array([
            [-11.5 * sc, y_guard - 3.5 * sc], [11.5 * sc, y_guard - 3.5 * sc],
            [14.2 * sc, y_guard + 1.0 * sc], [10.0 * sc, y_guard + 5.2 * sc],
            [-10.0 * sc, y_guard + 5.2 * sc], [-14.2 * sc, y_guard + 1.0 * sc],
        ], dtype=np.float64)
        guard = _beveled_poly(guard_pts, z_thick=9.6, bevel=1.6, z_base=0.0, bot_bevel=0.35, name="kunai_guard")

        # 3. Sculpted 4-facet diamond-section blade with CON-SAFE >= 2.2 mm blunt tip!
        tip_hw = max(1.25, 1.35 * sc)  # >= 2.5 mm full blunt tip width!
        blade_w = 19.5 * sc
        blade_L = np.array([
            [-7.2 * sc, y_guard + 2.0],
            [-blade_w, y_shldr],
            [-0.64 * blade_w, y_shldr + 0.46 * (y_tip - y_shldr)],
            [-tip_hw, y_tip],
        ], dtype=np.float64)
        blade_R = np.column_stack([-blade_L[:, 0], blade_L[:, 1]])

        def _kunai_blade_prof(s: float, u: np.ndarray, w_mm: float) -> np.ndarray:
            # Crisp central diamond spine keel peaking at 9.8 mm near shoulder, tapering safely to 3.4 mm at blunt tip!
            z_spine = 9.8 - 6.0 * (s ** 1.25)
            z_edge = 2.0 - 0.4 * s  # Blunt con-safe edges (>= 1.6 mm thick, zero razor edges!)
            d = np.abs(2.0 * u - 1.0)
            # Subtle twin fuller bevel grooves at d ~ 0.35
            fuller = -0.55 * math.sin(min(s * 1.2, 1.0) * math.pi) * np.exp(-np.power((d - 0.34) / 0.14, 2.0))
            return np.maximum(z_edge + (z_spine - z_edge) * (1.0 - d) + fuller, 1.6)

        blade = clip_flat_back_mm(
            build_sculpted_ribbon_mm(
                blade_L, blade_R, _kunai_blade_prof,
                n_s=72, n_u=28, z_base=-0.8, min_tip_w_mm=2.4, draft_inset=0.01, name="kunai_blade",
            )
        )
        # Decorative diamond pommel-neck collar rivet
        neck_gem = make_faceted_diamond_gem_mm(0.0, y_guard + 0.8 * sc, 3.6 * sc, 4.8 * sc, z_base=5.0, z_girdle=9.0, z_apex=10.8)
        kunai = clip_flat_back(union_all([ring, grip_core, guard, blade, neck_gem] + wraps), z_min=0.0)
        return _ground_manifold(kunai, center_xy=True)

    elif pt == "holster_clip":
        # Matching tactical kunai neck-retention holster + beveled webbing mount clip!
        ww = max(16.0, float(webbing_w_mm))
        clip_h = ww + 12.0
        clip_w = 34.0
        Z_base = 8.4
        # Base webbing plate with beveled strap slot
        base = _chamfered_box(clip_w, clip_h, Z_base, bevel=1.3, cx=0.0, cy=0.0, z0=0.0)
        slot = _beveled_slot_cutter(5.4, ww + 1.4, 0.0, Z_base, flare=0.8, cx=-9.8, cy=0.0)
        # Twin angled spring-retention scabbard jaws cradling the kunai neck/blade on +X side!
        jaw_pts = np.array([
            [2.0, -14.5], [17.0, -14.5], [22.0, -9.0], [22.0, 9.0], [17.0, 14.5], [2.0, 14.5],
        ], dtype=np.float64)
        cradle = _beveled_poly(jaw_pts, z_thick=15.0, bevel=1.5, z_base=0.0, bot_bevel=0.35, name="holster_cradle")
        # Channel cut through cradle accepting the kunai grip/guard cleanly
        ch_cut = _beveled_slot_cutter(12.2, 34.0, 4.2, 16.0, flare=1.0, cx=12.6, cy=0.0)
        mouth_cut = mf.Manifold.cube([9.0, 34.0, 14.0], center=True).translate([22.5, 0.0, 10.5])
        bolts = union_all([_hex_bolt_boss(0.0, sy, 2.2, Z_base - 2.0, Z_base + 0.5) for sy in (-0.36 * clip_h, 0.36 * clip_h)])
        holster = clip_flat_back(((base + cradle) - (slot + ch_cut + mouth_cut)) + bolts, z_min=0.0)
        return _ground_manifold(holster, center_xy=True)

    raise ValueError(f"Unknown kunai/holster part '{part}'. Expected 'kunai' or 'holster_clip'.")


# ---------------------------------------------------------------------------
# 8. Hollowed Ergonomic Tactical Cosplay Headphone Cup
# ---------------------------------------------------------------------------
def make_tactical_headphone_cup(
    w_mm: float = 66.0,
    h_mm: float = 82.0,
    z_depth: float = 22.0,
    style: str = "angular_tech",
    headband_slot_w: float = 14.0,
) -> mf.Manifold:
    """
    Hollowed ergonomic over-ear cosplay headphone cup (`angular_tech`,
    `star_wing`, `cyber_round`), resting flat on ear-pad rim `Z = 0` with
    angled chamfered acoustic grille details and integrated top headband
    pass-through channel (`headband_slot_w × 3.8 mm`).
    """
    W, H, D = float(w_mm), float(h_mm), max(15.0, float(z_depth))
    hw, hh = 0.5 * W, 0.5 * H
    st = style.lower().strip()
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []

    if st == "angular_tech":
        # Anby / Raze crisp angular octagonal sci-fi earcup shell with sculpted cushion rim & rotary dial!
        o_pts = _subdivide_polygon(np.array([
            [-0.58 * hw, -hh], [0.58 * hw, -hh], [hw, -0.58 * hh], [hw, 0.58 * hh],
            [0.58 * hw, hh], [-0.58 * hw, hh], [-hw, 0.58 * hh], [-hw, -0.58 * hh],
        ], dtype=np.float64), max_edge=6.0)
        shell = make_prism_from_rings(
            rings_xy=[o_pts * 0.96, o_pts * 1.03, o_pts * 1.03, o_pts * 0.90, o_pts * 0.72],
            rings_z=[0.0, 2.2, 0.34 * D, 0.78 * D, D],
            close_bot_pt=[0.0, 0.0, 0.0],
            close_top_pt=[0.0, 0.0, D],
            name="hp_ang_shell",
        )
        # Subtract recessed acoustic grille bay FIRST so angled louver slats & center bezel sit cleanly inside!
        bay_w, bay_h = 0.92 * hw, 1.06 * hh
        bay_cut = _chamfered_box(bay_w, bay_h, 5.0, bevel=0.8, cx=0.0, cy=0.0, z0=D - 3.2)
        parts.append(shell - bay_cut)
        for ry in np.linspace(-0.38 * hh, 0.38 * hh, 7):
            rib = (
                _chamfered_box(bay_w + 0.8, 3.0, 3.4, bevel=0.55, cx=0.0, cy=0.0, z0=-1.7)
                .rotate([18.0, 0.0, 0.0])
                .translate([0.0, float(ry), D - 2.1])
            )
            parts.append(rib)
        # 4 corner tactical hex bolts + twin flanking accent LED status bars + side knurled volume dial + yoke pivot pins!
        for sx in (-1.0, 1.0):
            parts.append(_chamfered_box(4.2, 0.64 * hh, 2.8, bevel=0.55, cx=sx * 0.62 * hw, cy=0.0, z0=D - 2.6))
            parts.append(make_domed_bead_mm(sx * 0.62 * hw, 0.36 * hh, 2.1, 2.1, z_base=D - 2.6, z_foot=D + 0.1, z_peak=D + 1.2, n_ang=18, n_rad=6))
            parts.append(make_domed_bead_mm(sx * 0.62 * hw, -0.36 * hh, 2.1, 2.1, z_base=D - 2.6, z_foot=D + 0.1, z_peak=D + 1.2, n_ang=18, n_rad=6))
            for sy in (-0.50 * hh, 0.50 * hh):
                parts.append(_hex_bolt_boss(sx * 0.54 * hw, sy, 2.4, D - 4.0, D + 0.35))
        # Center acoustic bezel badge boss across middle grille slats
        parts.append(make_beveled_diamond_bezel_mm(0.0, 0.0, 7.6, 10.2, 5.2, 7.2, 2.8, 4.0, z_base=D - 3.6, z_skirt=D - 0.8, z_ridge=D + 1.2, z_groove=D - 0.5))
        parts.append(make_faceted_diamond_gem_mm(0.0, 0.0, 2.8, 4.0, z_base=D - 2.0, z_girdle=D + 0.4, z_apex=D + 2.0))
        # Tactile knurled volume wheel protruding from rear lower edge
        wheel_g = _gear_polygon(14, 5.4, 6.4, tooth_frac=0.48)
        vol_wheel = _beveled_poly(wheel_g, z_thick=5.6, bevel=0.55, z_base=0.0, name="hp_vol_wheel").rotate([0.0, 90.0, 0.0]).translate([-hw - 1.2, -0.25 * hh, 0.42 * D])
        parts.append(vol_wheel)
        # Ergonomic hollow ear cavity on Z = 0 back
        cav_pts = o_pts * 0.78
        cuts.append(
            make_prism_from_rings(
                rings_xy=[cav_pts, cav_pts * 0.92, cav_pts * 0.58],
                rings_z=[-0.6, 0.42 * D, 0.64 * D],
                close_bot_pt=[0.0, 0.0, -0.6],
                close_top_pt=[0.0, 0.0, 0.66 * D],
                name="hp_ang_cav",
            )
        )

    elif st == "star_wing":
        # Seraphine / Robin pop-idol sculpted oval earcup with wing-crest fins & 5-pt star!
        ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
        ov = np.column_stack([hw * np.cos(ang), hh * np.sin(ang)])
        shell = make_prism_from_rings(
            rings_xy=[ov, ov * 1.02, ov * 0.88, ov * 0.64],
            rings_z=[0.0, 0.36 * D, 0.80 * D, D],
            close_bot_pt=[0.0, 0.0, 0.0],
            close_top_pt=[0.0, 0.0, D],
            name="hp_star_shell",
        )
        # Beveled outer star-ring halo + proud faceted 5-point idol star centerpiece
        ring_o = np.column_stack([0.62 * hw * np.cos(ang), 0.62 * hw * np.sin(ang)])
        ring_i = np.column_stack([0.48 * hw * np.cos(ang), 0.48 * hw * np.sin(ang)])
        parts.append(shell)
        parts.append(make_beveled_frame_ring(ring_o, 0.5 * (ring_o + ring_i), ring_i, z_base=D - 3.2, z_outer_lip=D - 0.6, z_ridge=D + 1.4, z_inner_lip=D - 0.6, name="hp_star_ring"))
        parts.append(make_radial_star_mm(0.0, 0.0, 5, 0.46 * hw, 0.46 * hw, 0.20 * hw, z_base=D - 3.0, z_skirt=D - 0.4, z_valley=D + 0.6, z_apex=D + 2.6))
        # Sweeping sculpted twin idol wing-fins projecting cleanly from solid outer rim (-X)
        w_L = [(-0.84 * hw, 0.14 * hh), (-1.28 * hw, 0.52 * hh), (-1.42 * hw, 0.92 * hh)]
        w_R = [(-0.74 * hw, -0.14 * hh), (-1.00 * hw, 0.20 * hh), (-1.16 * hw, 0.66 * hh)]
        wing = clip_flat_back_mm(build_sculpted_ribbon_mm(w_L, w_R, prof_baroque_keel(z_foot=2.4, z_peak_fn=0.56 * D, sharpness=0.65), n_s=40, n_u=20, z_base=-0.5, name="hp_wing"))
        parts.append(wing)
        # Ergonomic oval ear cavity (stays safely inside 0.74 * ov so wing root is 100% solid!)
        cav_ov = ov * 0.72
        cuts.append(
            make_prism_from_rings(
                rings_xy=[cav_ov, cav_ov * 0.90, cav_ov * 0.56],
                rings_z=[-0.6, 0.42 * D, 0.64 * D],
                close_bot_pt=[0.0, 0.0, -0.6],
                close_top_pt=[0.0, 0.0, 0.66 * D],
                name="hp_star_cav",
            )
        )

    elif st == "cyber_round":
        # Judy / Cyberpunk retro-studio concentric circular acoustic earcup!
        r_cup = 0.5 * max(W, H * 0.88)
        prof_c = np.array([
            [0.0, 0.0], [r_cup, 0.0], [r_cup, 0.32 * D], [r_cup + 1.4, 0.42 * D],
            [r_cup + 1.4, 0.56 * D], [0.94 * r_cup, 0.66 * D], [0.82 * r_cup, 0.88 * D],
            [0.64 * r_cup, D], [0.0, D],
        ], dtype=np.float64)
        parts.append(mf.Manifold.revolve(mf.CrossSection([_ensure_ccw(prof_c)]), circular_segments=64))
        # Raised rotary knurled center cap + 12 radial recessed acoustic vent slots!
        parts.append(make_domed_bead_mm(0.0, 0.0, 0.34 * r_cup, 0.34 * r_cup, z_base=D - 2.0, z_foot=D + 0.2, z_peak=D + 2.2, n_ang=32, n_rad=9))
        for k in range(12):
            cuts.append(mf.Manifold.cube([0.24 * r_cup, 2.2, 3.8], center=False).translate([0.38 * r_cup, -1.1, D - 2.6]).rotate([0.0, 0.0, k * 30.0]))
        # Bottom micro-jack cable port boss
        parts.append(mf.Manifold.cylinder(8.0, 4.4, 3.6, circular_segments=22).rotate([90.0, 0.0, 0.0]).translate([0.0, -r_cup + 2.0, 0.34 * D]))
        cuts.append(mf.Manifold.cylinder(0.66 * D + 0.6, 0.78 * r_cup, 0.58 * r_cup, circular_segments=48).translate([0.0, 0.0, -0.6]))
    else:
        raise ValueError(f"Unknown headphone cup style '{style}'")

    # Top reinforced headband pass-through yoke boss (`headband_slot_w x 4.2 mm` passing right through into ear cavity!)
    y_top_cup = (0.5 * max(W, H * 0.88)) if st == "cyber_round" else hh
    hb_w = max(12.0, float(headband_slot_w))
    yoke_w = hb_w + 8.4
    yoke = _chamfered_box(yoke_w, 14.5, 11.4, bevel=1.3, cx=0.0, cy=y_top_cup + 2.6, z0=0.0)
    parts.append(yoke)
    # Full pass-through slot along Y from outside yoke top (+Y) straight into the hollow ear cavity!
    hb_slot = mf.Manifold.cube([hb_w + 0.6, 26.0, 4.2], center=False).translate([-0.5 * (hb_w + 0.6), y_top_cup - 13.0, 2.6])
    cuts.append(hb_slot)

    cup = clip_flat_back(union_all(parts) - union_all(cuts), z_min=0.0)
    return _ground_manifold(cup, center_xy=True)


# ---------------------------------------------------------------------------
# 9. Dog Tags, Micro-Cassettes, Grenade-Pin Fobs & Zipper Pulls
# ---------------------------------------------------------------------------
def make_dog_tag_or_keychain_fob(
    w_mm: float = 28.0,
    h_mm: float = 48.0,
    style: str = "dog_tag",
    z_thick: float = 3.8,
) -> mf.Manifold:
    """
    Compact detailed cosplay charms & hardware fobs (`dog_tag`, `cassette`,
    `grenade_pin`, `zip_pull`) with recessed relief & reinforced keyring eyelet.
    """
    W, H, Z = float(w_mm), float(h_mm), max(3.0, float(z_thick))
    hw, hh = 0.5 * W, 0.5 * H
    st = style.lower().strip()

    if st == "dog_tag":
        # Classic military stadium dog tag with rolled silencer lip, recessed stamped bars & top eyelet!
        r_end = hw
        straight = max(2.0, H - 2.0 * r_end)
        pts = []
        for a in np.linspace(0.0, math.pi, 22):
            pts.append((r_end * math.cos(a), 0.5 * straight + r_end * math.sin(a)))
        for a in np.linspace(math.pi, 2.0 * math.pi, 22):
            pts.append((r_end * math.cos(a), -0.5 * straight + r_end * math.sin(a)))
        outer = _ensure_ccw(np.asarray(pts))
        body = _beveled_poly(outer, z_thick=Z, bevel=0.85, bot_bevel=0.30, name="dog_tag_body")
        inner = _offset_polygon_inward(outer, 3.0)
        bay_cut = _beveled_poly(inner, z_thick=1.6, bevel=0.45, z_base=Z - 1.15, bot_bevel=0.0, name="dog_tag_bay")
        # Raised military data-strip relief lines + micro-notch indent on side
        bars = union_all([
            _chamfered_box(0.58 * W, 1.9, 1.35, bevel=0.3, cx=0.0, cy=float(by), z0=Z - 1.2)
            for by in (0.14 * H, -0.02 * H, -0.18 * H)
        ])
        hole = _beveled_slot_cutter(4.4, 4.4, 0.0, Z, flare=0.55, cx=0.0, cy=hh - 6.2)
        notch = mf.Manifold.cylinder(Z + 2.0, 2.2, 2.2, circular_segments=16).translate([hw + 0.6, -0.18 * H, -0.5])
        return _ground_manifold(clip_flat_back((body - bay_cut - hole - notch) + bars, z_min=0.0), center_xy=True)

    elif st == "cassette":
        # Retro-tech mini cassette tape charm (ZZZ / Cyberpunk)
        cw = max(W, 1.35 * min(W, H))
        ch = max(0.64 * cw, 24.0)
        hcw, hch = 0.5 * cw, 0.5 * ch
        c = 2.0
        o_pts = np.array([
            [-hcw + c, -hch], [hcw - c, -hch], [hcw, -hch + c], [hcw, hch - c],
            [hcw - c, hch], [-hcw + c, hch], [-hcw, hch - c], [-hcw, -hch + c],
        ], dtype=np.float64)
        body = _beveled_poly(o_pts, z_thick=Z, bevel=0.75, bot_bevel=0.25, name="cass_body")
        # Recessed top label bay & central tape window
        label_cut = _chamfered_box(0.84 * cw, 0.56 * ch, 1.4, bevel=0.3, cx=0.0, cy=0.12 * ch, z0=Z - 0.95)
        win_cut = _chamfered_box(0.32 * cw, 0.24 * ch, 1.8, bevel=0.25, cx=0.0, cy=0.08 * ch, z0=Z - 1.35)
        # Twin sculpted 6-tooth spoked tape reels!
        reels = []
        for sx in (-1.0, 1.0):
            rx = sx * 0.23 * cw
            ry = 0.08 * ch
            g_p = _gear_polygon(6, 0.11 * ch, 0.16 * ch, tooth_frac=0.42)
            reels.append(_beveled_poly(g_p + np.array([rx, ry]), z_thick=1.35, bevel=0.25, z_base=Z - 1.1, bot_bevel=0.0, name="cass_reel"))
        # Trapezoidal lower pinch-roller bridge
        trap = np.array([[-0.32 * cw, -hch], [0.32 * cw, -hch], [0.25 * cw, -0.44 * hch], [-0.25 * cw, -0.44 * hch]], dtype=np.float64)
        bridge = _beveled_poly(trap, z_thick=Z + 0.55, bevel=0.55, z_base=0.0, bot_bevel=0.25, name="cass_trap")
        # Top corner keyring eyelet
        eye = make_jump_ring_eyelet(hcw - 4.0, hch + 2.4, outer_r=4.2, hole_r=2.0, z_base=0.0, z_top=Z, bevel=0.6, n_seg=28)
        return _ground_manifold(clip_flat_back(((body - label_cut - win_cut) + union_all(reels) + bridge + eye), z_min=0.0), center_xy=True)

    elif st == "grenade_pin":
        # Tactical safety-pin fob: chunky chamfered pull-ring + ribbed striker tab + danger chevron!
        r_out = max(13.5, 0.52 * W)
        r_in = r_out - 4.4
        ang = np.linspace(0.0, 2.0 * math.pi, 44, endpoint=False)
        cy_ring = 0.5 * H - r_out
        ro = np.column_stack([r_out * np.cos(ang), cy_ring + r_out * np.sin(ang)])
        ri = np.column_stack([r_in * np.cos(ang), cy_ring + r_in * np.sin(ang)])
        ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=1.2, z_ridge=Z + 0.6, z_inner_lip=1.2, name="pin_ring")
        # Ribbed cotter neck + angled striker tab
        neck = _chamfered_box(7.2, 10.5, Z, bevel=0.75, cx=0.0, cy=cy_ring - r_out - 2.5, z0=0.0)
        tab_h = max(16.0, H - 2.0 * r_out - 2.0)
        tab_y = cy_ring - r_out - 4.0 - 0.5 * tab_h
        tab = _chamfered_box(0.68 * W, tab_h, Z, bevel=0.85, cx=0.0, cy=tab_y, z0=0.0)
        # Twin cotter split-pin groove & recessed chevron warning slot
        groove = _chamfered_box(2.2, 0.70 * tab_h, 1.6, bevel=0.3, cx=0.0, cy=tab_y, z0=Z - 1.1)
        riv = make_domed_bead_mm(0.0, cy_ring - r_out - 1.5, 2.6, 2.6, z_base=1.0, z_foot=Z - 0.2, z_peak=Z + 1.0, n_ang=20, n_rad=6)
        return _ground_manifold(clip_flat_back((ring + neck + tab + riv) - groove, z_min=0.0), center_xy=True)

    elif st == "zip_pull":
        # Ergonomic tapered techwear jacket zipper pull with diamond-knurled thumb pad!
        pts = np.array([
            [-0.24 * W, hh - 4.0], [0.24 * W, hh - 4.0],
            [0.44 * W, -0.05 * hh], [0.50 * W, -0.78 * hh],
            [0.32 * W, -hh], [-0.32 * W, -hh],
            [-0.50 * W, -0.78 * hh], [-0.44 * W, -0.05 * hh],
        ], dtype=np.float64)
        body = _beveled_poly(pts, z_thick=Z, bevel=0.95, bot_bevel=0.30, name="zip_body")
        # Tactile thumb recess bay with 4 raised chamfered grip ribs
        bay = _chamfered_box(0.56 * W, 0.44 * H, 1.4, bevel=0.35, cx=0.0, cy=-0.16 * H, z0=Z - 0.95)
        ribs = union_all([
            _chamfered_box(0.46 * W, 1.7, 1.35, bevel=0.3, cx=0.0, cy=float(ry), z0=Z - 1.05)
            for ry in np.linspace(-0.32 * H, 0.0, 4)
        ])
        eye = make_jump_ring_eyelet(0.0, hh - 2.2, outer_r=4.6, hole_r=2.1, z_base=0.0, z_top=Z, bevel=0.65, n_seg=32)
        return _ground_manifold(clip_flat_back((body - bay) + ribs + eye, z_min=0.0), center_xy=True)

    raise ValueError(f"Unknown fob style '{style}'")


# ---------------------------------------------------------------------------
# 10. Witcher & Heraldic Sculpted Facet Medallions (6 Iconic Styles)
# ---------------------------------------------------------------------------
def make_witcher_or_heraldic_medallion(
    dia_mm: float = 56.0,
    style: str = "wolf_facet",
    z_thick: float = 8.8,
    mount: str = "bail_and_magnet",
) -> mf.Manifold:
    """
    Museum-grade sharp multi-facet sculptural medallions with deep paint V-grooves,
    top chain bail, and flush rear magnet bay:
      - `wolf_facet` (Geralt / School of the Wolf)
      - `cat_facet` (Ciri / School of the Cat)
      - `lynx_facet` (Witcher 4 / School of the Lynx)
      - `expedition_33` (Clair Obscur gilded Belle Epoque "33" crest)
      - `hallownest_seal` (Hollow Knight / Silksong horned-crown filigree seal)
      - `obsidian_star` (Yennefer 8-point obsidian star + filigree halo ring)
    """
    D = float(dia_mm)
    R = 0.5 * D
    Z = max(6.4, float(z_thick))
    st = style.lower().strip()
    sc = D / 56.0
    parts: list[mf.Manifold] = []
    cuts: list[mf.Manifold] = []
    y_bail = R + 2.5

    if st in ("wolf_facet", "cat_facet", "lynx_facet"):
        # Heavy beveled heraldic backing disc (gives clean Z=0 rear magnet mount & high contrast framing!)
        ang = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False)
        disc_o = np.column_stack([0.88 * R * np.cos(ang), 0.88 * R * np.sin(ang)])
        disc = _beveled_poly(disc_o, z_thick=0.52 * Z, bevel=1.6, bot_bevel=0.40, name="med_disc")
        parts.append(disc)

        # Raised faceted ring border framing the school beast
        r_o = np.column_stack([0.92 * R * np.cos(ang), 0.92 * R * np.sin(ang)])
        r_i = np.column_stack([0.78 * R * np.cos(ang), 0.78 * R * np.sin(ang)])
        parts.append(make_beveled_frame_ring(r_o, 0.5 * (r_o + r_i), r_i, z_base=0.0, z_outer_lip=2.4, z_ridge=0.68 * Z, z_inner_lip=0.45 * Z, name="med_ring"))

        if st == "wolf_facet":
            # Geralt School of the Wolf: bold low-poly roaring wolf head with swept ears, flared 3-spike mane & sharp snout keel!
            # Sculpted cranial shield & faceted snout ridge
            snout_pts = np.array([
                [0.0, 0.56 * R], [-0.46 * R, 0.28 * R], [-0.34 * R, -0.34 * R],
                [-0.22 * R, -0.84 * R], [0.0, -0.98 * R],
                [0.22 * R, -0.84 * R], [0.34 * R, -0.34 * R], [0.46 * R, 0.28 * R],
            ], dtype=np.float64)
            head = make_prism_from_rings(
                rings_xy=[snout_pts, snout_pts * 0.94, snout_pts * 0.52],
                rings_z=[0.0, 0.58 * Z, Z + 1.4],
                close_bot_pt=[0.0, -0.10 * R, 0.0],
                close_top_pt=[0.0, -0.18 * R, Z + 2.4],
                name="wolf_head",
            )
            # Blended sculpted snout bridge keel + crisp triangular faceted wolf nose tip
            n_L = [(0.0, 0.44 * R), (-6.8 * sc, 0.05 * R), (-5.2 * sc, -0.58 * R), (0.0, -0.92 * R)]
            nose_keel = clip_flat_back_mm(build_sculpted_ribbon_mm(n_L, [(-x, y) for x, y in n_L], prof_baroque_keel(z_foot=0.58 * Z, z_peak_fn=Z + 2.2, sharpness=0.68), n_s=36, n_u=16, z_base=0.0, name="wolf_nose"))
            wolf_tip = make_faceted_diamond_gem_mm(0.0, -0.78 * R, 4.6 * sc, 3.8 * sc, z_base=0.45 * Z, z_girdle=Z + 0.5, z_apex=Z + 2.3)
            # Swept pointed wolf ears rising proudly past top rim
            ear_r = _beveled_poly(
                np.array([[0.18 * R, 0.40 * R], [0.58 * R, 0.34 * R], [0.76 * R, 0.96 * R], [0.30 * R, 0.72 * R]], dtype=np.float64),
                z_thick=Z + 0.6, bevel=1.4, z_base=0.0, center_peak_add=0.7, name="wolf_ear",
            )
            # 3 jagged cheek mane ruffs per side!
            mane_r = union_all([
                _beveled_poly(
                    np.array([[0.32 * R, y0 + 5.0 * sc], [0.32 * R, y0 - 4.0 * sc], [x_tip * R, y0 - 7.5 * sc], [0.64 * R, y0 + 1.5 * sc]], dtype=np.float64),
                    z_thick=0.84 * Z, bevel=1.1, z_base=0.0, center_peak_add=0.5, name="wolf_mane",
                )
                for (y0, x_tip) in [(0.16 * R, 1.02), (-0.16 * R, 1.06), (-0.48 * R, 0.88)]
            ])
            # Fierce angled brow ridge + deep recessed glowing eye V-slits + bared fangs!
            brow_r = _beveled_poly(
                np.array([[0.06 * R, 0.14 * R], [0.46 * R, 0.32 * R], [0.50 * R, 0.18 * R], [0.10 * R, 0.02 * R]], dtype=np.float64),
                z_thick=Z + 1.6, bevel=0.8, z_base=0.45 * Z, name="wolf_brow",
            )
            eye_cut_r = _beveled_poly(
                np.array([[0.12 * R, 0.02 * R], [0.40 * R, 0.15 * R], [0.36 * R, -0.02 * R], [0.14 * R, -0.08 * R]], dtype=np.float64),
                z_thick=4.2, bevel=0.6, z_base=Z - 1.2, bot_bevel=0.0, name="wolf_eye",
            )
            fang_r = _beveled_poly(
                np.array([[0.12 * R, -0.58 * R], [0.22 * R, -0.56 * R], [0.17 * R, -0.84 * R]], dtype=np.float64),
                z_thick=Z + 0.8, bevel=0.45, z_base=0.40 * Z, name="wolf_fang",
            )
            parts.extend([head, nose_keel, wolf_tip, mirror_x_union(ear_r + mane_r + brow_r + fang_r)])
            cuts.append(mirror_x_union(eye_cut_r))
            y_bail = 0.90 * R + 2.5

        elif st == "cat_facet":
            # Ciri School of the Cat: sleek angular feline head, tall sharp vertical ears & slit eyes!
            cat_pts = np.array([
                [0.0, 0.58 * R], [-0.54 * R, 0.36 * R], [-0.66 * R, -0.14 * R],
                [-0.36 * R, -0.66 * R], [0.0, -0.86 * R],
                [0.36 * R, -0.66 * R], [0.66 * R, -0.14 * R], [0.54 * R, 0.36 * R],
            ], dtype=np.float64)
            head = make_prism_from_rings(
                rings_xy=[cat_pts, cat_pts * 0.92, cat_pts * 0.48],
                rings_z=[0.0, 0.58 * Z, Z + 1.5],
                close_bot_pt=[0.0, -0.06 * R, 0.0],
                close_top_pt=[0.0, -0.12 * R, Z + 2.4],
                name="cat_head",
            )
            ear_r = _beveled_poly(
                np.array([[0.16 * R, 0.42 * R], [0.54 * R, 0.24 * R], [0.58 * R, 1.04 * R], [0.26 * R, 0.72 * R]], dtype=np.float64),
                z_thick=Z + 0.9, bevel=1.3, z_base=0.0, center_peak_add=0.7, name="cat_ear",
            )
            cheek_r = _beveled_poly(
                np.array([[0.48 * R, 0.04 * R], [0.98 * R, -0.06 * R], [0.84 * R, -0.34 * R], [0.40 * R, -0.38 * R]], dtype=np.float64),
                z_thick=0.82 * Z, bevel=1.1, z_base=0.0, center_peak_add=0.5, name="cat_cheek",
            )
            # Deep vertical slit-eye V-grooves + sculpted feline nose bridge keel + feline nose diamond
            c_L = [(0.0, 0.48 * R), (-4.0 * sc, 0.08 * R), (-3.2 * sc, -0.44 * R), (0.0, -0.78 * R)]
            cat_keel = clip_flat_back_mm(build_sculpted_ribbon_mm(c_L, [(-x, y) for x, y in c_L], prof_baroque_keel(z_foot=0.55 * Z, z_peak_fn=Z + 2.5, sharpness=0.72), n_s=36, n_u=16, z_base=0.0, name="cat_keel"))
            brow_c = _beveled_poly(
                np.array([[0.06 * R, 0.16 * R], [0.46 * R, 0.30 * R], [0.48 * R, 0.18 * R], [0.10 * R, 0.04 * R]], dtype=np.float64),
                z_thick=Z + 1.4, bevel=0.75, z_base=0.45 * Z, name="cat_brow",
            )
            eye_cut_r = _beveled_poly(
                np.array([[0.14 * R, 0.02 * R], [0.42 * R, 0.16 * R], [0.36 * R, -0.10 * R], [0.16 * R, -0.10 * R]], dtype=np.float64),
                z_thick=4.2, bevel=0.6, z_base=Z - 1.3, bot_bevel=0.0, name="cat_eye",
            )
            nose = make_faceted_diamond_gem_mm(0.0, -0.44 * R, 4.4 * sc, 3.6 * sc, z_base=0.4 * Z, z_girdle=Z + 0.6, z_apex=Z + 2.7)
            parts.extend([head, cat_keel, nose, mirror_x_union(ear_r + cheek_r + brow_c)])
            cuts.append(mirror_x_union(eye_cut_r))
            y_bail = 0.90 * R + 2.5

        else:  # lynx_facet
            # Witcher 4 School of the Lynx: tufted tall ears, broad flared mutton-chop cheeks & forehead diamond!
            lynx_pts = np.array([
                [0.0, 0.60 * R], [-0.52 * R, 0.36 * R], [-0.72 * R, -0.08 * R],
                [-0.50 * R, -0.68 * R], [0.0, -0.88 * R],
                [0.50 * R, -0.68 * R], [0.72 * R, -0.08 * R], [0.52 * R, 0.36 * R],
            ], dtype=np.float64)
            head = make_prism_from_rings(
                rings_xy=[lynx_pts, lynx_pts * 0.92, lynx_pts * 0.46],
                rings_z=[0.0, 0.58 * Z, Z + 1.5],
                close_bot_pt=[0.0, -0.06 * R, 0.0],
                close_top_pt=[0.0, -0.12 * R, Z + 2.5],
                name="lynx_head",
            )
            # Sculpted dorsal lynx nose-ridge keel + tufted lynx ears + flaring mutton-chop cheek ruffs!
            l_L = [(0.0, 0.50 * R), (-4.2 * sc, 0.06 * R), (-3.5 * sc, -0.46 * R), (0.0, -0.80 * R)]
            lynx_keel = clip_flat_back_mm(build_sculpted_ribbon_mm(l_L, [(-x, y) for x, y in l_L], prof_baroque_keel(z_foot=0.55 * Z, z_peak_fn=Z + 2.5, sharpness=0.72), n_s=36, n_u=16, z_base=0.0, name="lynx_keel"))
            ear_r = _beveled_poly(
                np.array([[0.18 * R, 0.42 * R], [0.54 * R, 0.28 * R], [0.68 * R, 1.05 * R], [0.40 * R, 0.94 * R]], dtype=np.float64),
                z_thick=Z + 0.9, bevel=1.3, z_base=0.0, center_peak_add=0.7, name="lynx_ear",
            )
            ruff_r = _beveled_poly(
                np.array([[0.48 * R, 0.06 * R], [1.06 * R, -0.18 * R], [0.92 * R, -0.58 * R], [0.42 * R, -0.66 * R]], dtype=np.float64),
                z_thick=0.88 * Z, bevel=1.2, z_base=0.0, center_peak_add=0.6, name="lynx_ruff",
            )
            brow_l = _beveled_poly(
                np.array([[0.06 * R, 0.16 * R], [0.48 * R, 0.30 * R], [0.50 * R, 0.18 * R], [0.10 * R, 0.04 * R]], dtype=np.float64),
                z_thick=Z + 1.4, bevel=0.75, z_base=0.45 * Z, name="lynx_brow",
            )
            crest = make_faceted_diamond_gem_mm(0.0, 0.28 * R, 4.2 * sc, 7.6 * sc, z_base=0.5 * Z, z_girdle=Z + 0.8, z_apex=Z + 2.8)
            lynx_nose = make_faceted_diamond_gem_mm(0.0, -0.52 * R, 4.4 * sc, 3.6 * sc, z_base=0.4 * Z, z_girdle=Z + 0.6, z_apex=Z + 2.6)
            lynx_studs = union_all([
                make_domed_bead_mm(0.84 * R * math.cos(math.radians(a)), 0.84 * R * math.sin(math.radians(a)), 1.8 * sc, 1.8 * sc, z_base=1.5, z_foot=0.55 * Z, z_peak=0.84 * Z, n_ang=16, n_rad=6)
                for a in (0.0, 45.0, 135.0, 180.0, 225.0, 270.0, 315.0)
            ])
            eye_cut_r = _beveled_poly(
                np.array([[0.15 * R, 0.04 * R], [0.44 * R, 0.16 * R], [0.38 * R, -0.08 * R], [0.16 * R, -0.08 * R]], dtype=np.float64),
                z_thick=4.2, bevel=0.6, z_base=Z - 1.3, bot_bevel=0.0, name="lynx_eye",
            )
            parts.extend([head, lynx_keel, crest, lynx_nose, lynx_studs, mirror_x_union(ear_r + ruff_r + brow_l)])
            cuts.append(mirror_x_union(eye_cut_r))
            y_bail = 0.90 * R + 2.5

    elif st == "expedition_33":
        # Clair Obscur: Expedition 33 Belle Epoque gilded scalloped crest medallion with bold extruded "33"!
        z_bay = max(3.6, Z - 2.6)
        ang = np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False)
        # Subtle 16-lobe Belle Epoque scalloped outer border
        r_scal = R * (0.95 + 0.05 * np.cos(16.0 * ang))
        outer = np.column_stack([r_scal * np.cos(ang), r_scal * np.sin(ang)])
        base = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.40, name="e33_base")
        bay_cut = mf.Manifold.cylinder(Z - z_bay + 2.0, 0.72 * R, 0.78 * R, circular_segments=56).translate([0.0, 0.0, z_bay])
        parts.append(base - bay_cut)
        # 16 domed gilt pearls around outer scallop rim
        for k in range(16):
            a = k * (2.0 * math.pi / 16.0)
            parts.append(make_domed_bead_mm(0.86 * R * math.cos(a), 0.86 * R * math.sin(a), 1.9 * sc, 1.9 * sc, z_base=z_bay, z_foot=Z - 0.4, z_peak=Z + 1.0, n_ang=16, n_rad=6))
        # Extruded bold "33" via build123d.Text!
        txt_s = bd.extrude(bd.Text("33", font_size=21.0 * sc, font_style=bd.FontStyle.BOLD, align=(bd.Align.CENTER, bd.Align.CENTER)), (Z - z_bay) + 1.1)
        txt_m = _bd_to_manifold(txt_s, tol=0.04, ang_tol=0.14, name="e33_33")
        tbb = txt_m.bounding_box()
        txt_m = txt_m.translate([-0.5 * (tbb[0] + tbb[3]), -0.5 * (tbb[1] + tbb[4]), -tbb[2] + z_bay - 0.4])
        parts.append(txt_m)
        # Flanking baroque starbursts above & below "33"
        parts.append(make_orthogonal_4pt_star_mm(0.0, 0.50 * R, 5.2 * sc, 5.2 * sc, 5.2 * sc, 1.6 * sc, 1.6 * sc, z_base=z_bay - 0.3, z_skirt=z_bay + 0.5, z_valley=Z - 0.4, z_apex=Z + 0.8))
        parts.append(make_orthogonal_4pt_star_mm(0.0, -0.50 * R, 5.2 * sc, 5.2 * sc, 5.2 * sc, 1.6 * sc, 1.6 * sc, z_base=z_bay - 0.3, z_skirt=z_bay + 0.5, z_valley=Z - 0.4, z_apex=Z + 0.8))
        y_bail = R + 2.2

    elif st == "hallownest_seal":
        # Hollow Knight / Silksong pointed oval Hallownest Seal with raised symmetrical horned-crown filigree glyph!
        z_bay = max(3.6, Z - 2.6)
        ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
        # Gothic vertical pointed-arch oval (taller by 1.22x, width 0.86x)
        sx = 0.84 * R * np.cos(ang)
        sy = 1.16 * R * np.sin(ang) * (1.0 + 0.08 * np.abs(np.sin(ang)))
        outer = _ensure_ccw(np.column_stack([sx, sy]))
        base = _beveled_poly(outer, z_thick=Z, bevel=1.8, bot_bevel=0.40, name="hk_seal_base")
        inner = _offset_polygon_inward(outer, 4.6 * sc)
        bay_cut = make_prism_from_rings(
            rings_xy=[inner, _offset_polygon_inward(outer, 3.6 * sc), _offset_polygon_inward(outer, 3.6 * sc)],
            rings_z=[z_bay, Z + 0.1, Z + 2.5],
            close_bot_pt=[0.0, 0.0, z_bay],
            close_top_pt=[0.0, 0.0, Z + 2.5],
            name="hk_bay",
        )
        parts.append(base - bay_cut)
        # Raised Pale King / Hallownest symmetrical horned-crown filigree ribbons!
        h1_L = [(0.0, -0.78 * R), (4.5 * sc, -0.35 * R), (11.5 * sc, 0.10 * R), (13.0 * sc, 0.58 * R), (7.5 * sc, 0.82 * R)]
        h1_R = [(0.0, -0.58 * R), (1.8 * sc, -0.25 * R), (7.5 * sc, 0.12 * R), (9.0 * sc, 0.54 * R), (5.5 * sc, 0.78 * R)]
        horn_r = clip_flat_back_mm(build_sculpted_ribbon_mm(h1_L, h1_R, prof_baroque_keel(z_foot=z_bay + 0.2, z_peak_fn=Z + 1.0, sharpness=0.68), n_s=44, n_u=18, z_base=z_bay - 0.6, name="hk_horn"))
        # Central vertical lance & 3-prong Pale King crown peak
        lance_L = [(0.0, 0.90 * R), (-2.8 * sc, 0.25 * R), (-2.2 * sc, -0.45 * R), (0.0, -0.84 * R)]
        lance = clip_flat_back_mm(build_sculpted_ribbon_mm(lance_L, [(-x, y) for x, y in lance_L], prof_baroque_keel(z_foot=z_bay + 0.2, z_peak_fn=Z + 1.2, sharpness=0.72), n_s=44, n_u=18, z_base=z_bay - 0.6, name="hk_lance"))
        center_gem = make_faceted_diamond_gem_mm(0.0, 0.12 * R, 5.2 * sc, 8.2 * sc, z_base=z_bay - 0.3, z_girdle=Z + 0.2, z_apex=Z + 2.2)
        parts.extend([mirror_x_union(horn_r), lance, center_gem])
        y_bail = 1.25 * R + 2.0

    elif st == "obsidian_star":
        # Yennefer of Vengerberg 8-point faceted obsidian star choker medallion + silver filigree ring!
        star = make_radial_star_mm(
            0.0, 0.0, n_points=8, r_outer_even=R, r_outer_odd=0.78 * R, r_valley=0.38 * R,
            z_base=0.0, z_skirt=2.4, z_valley=0.58 * Z, z_apex=Z + 1.2, phase_deg=90.0, name="yen_star",
        )
        # Interlocking beaded silver halo ring tying the star arms
        ang = np.linspace(0.0, 2.0 * math.pi, 56, endpoint=False)
        ro = np.column_stack([0.66 * R * np.cos(ang), 0.66 * R * np.sin(ang)])
        ri = np.column_stack([0.54 * R * np.cos(ang), 0.54 * R * np.sin(ang)])
        halo_ring = make_beveled_frame_ring(ro, 0.5 * (ro + ri), ri, z_base=0.0, z_outer_lip=2.0, z_ridge=0.72 * Z, z_inner_lip=2.0, name="yen_ring")
        beads = union_all([
            make_domed_bead_mm(0.60 * R * math.cos(math.radians(k * 22.5)), 0.60 * R * math.sin(math.radians(k * 22.5)), 1.9 * sc, 1.9 * sc, z_base=1.5, z_foot=0.62 * Z, z_peak=0.88 * Z, n_ang=16, n_rad=6)
            for k in range(16)
        ])
        # Center beveled bezel & proud faceted obsidian diamond gem!
        bez = make_beveled_diamond_bezel_mm(0.0, 0.0, 0.30 * R, 0.30 * R, 0.22 * R, 0.22 * R, 0.13 * R, 0.13 * R, z_base=0.0, z_skirt=0.45 * Z, z_ridge=Z + 0.9, z_groove=0.70 * Z)
        gem = make_faceted_diamond_gem_mm(0.0, 0.0, 0.13 * R, 0.13 * R, z_base=0.45 * Z, z_girdle=Z + 0.3, z_apex=Z + 2.4)
        parts.extend([star, halo_ring, beads, bez, gem])
        y_bail = R + 1.8
    else:
        raise ValueError(f"Unknown medallion style '{style}'")

    # Top chain bail loop (when "bail" in mount)
    mt = (mount or "none").lower().strip()
    if "bail" in mt:
        gus = _chamfered_box(7.8 * sc, 6.8 * sc, 0.55 * Z, bevel=0.8, cx=0.0, cy=y_bail - 2.6 * sc, z0=0.0)
        bail = make_jump_ring_eyelet(0.0, y_bail + 2.0 * sc, outer_r=6.0 * sc, hole_r=2.8 * sc, z_base=0.0, z_top=0.58 * Z, bevel=0.85, n_seg=36)
        parts.extend([gus, bail])

    med = union_all(parts)
    if cuts:
        med = med - union_all(cuts)
    med = clip_flat_back(med, z_min=0.0)
    med = _apply_safe_rear_mount(med, mount=mt, w_mm=D, h_mm=D, z_floor_avail=0.52 * Z, cy_hint=0.0)
    return _ground_manifold(med, center_xy=True)


if __name__ == "__main__":
    print("Self-testing cosplay_techwear_and_tactical_primitives.py ...")
    tests = [
        ("cobra_male", make_tactical_qr_buckle(25.0, "cobra", part="male")),
        ("cobra_female", make_tactical_qr_buckle(25.0, "cobra", part="female")),
        ("cobra_one", make_tactical_qr_buckle(25.0, "cobra", part="frame_onepiece")),
        ("sr_male", make_tactical_qr_buckle(25.0, "side_release", part="male")),
        ("hex_clasp", make_tactical_qr_buckle(25.0, "hex_clasp", part="frame_onepiece")),
        ("badge_hex_33", make_chamfered_faction_badge(46.0, 46.0, shape="hex", emblem_style="numeral", numeral_text="33")),
        ("badge_shield_star", make_chamfered_faction_badge(46.0, 52.0, shape="shield", emblem_style="star")),
        ("respirator_can", make_curved_respirator_or_visor("respirator", with_canisters=True)),
        ("cyber_visor", make_curved_respirator_or_visor("cyber_visor")),
        ("biker_goggles", make_curved_respirator_or_visor("biker_goggles")),
        ("hex_glasses", make_curved_respirator_or_visor("hex_glasses")),
        ("round_glasses", make_curved_respirator_or_visor("round_glasses")),
        ("sandevistan", make_sandevistan_spine_link()),
        ("sandevistan_end", make_sandevistan_spine_link(is_end_cap=True)),
        ("watch_roman", make_pocket_watch_or_clock_dial(style="roman_gear")),
        ("watch_dante", make_pocket_watch_or_clock_dial(style="dante_flame")),
        ("watch_fob", make_pocket_watch_or_clock_dial(style="expedition_fob")),
        ("watch_chrono", make_pocket_watch_or_clock_dial(style="chrono_tech")),
        ("id_vert_hex", make_tactical_id_card_holder(orientation="vertical", bevel_style="hex_tech")),
        ("id_horiz_corp", make_tactical_id_card_holder(orientation="horizontal", bevel_style="corporate_clean")),
        ("kunai", make_kunai_or_holster_clip("kunai")),
        ("holster", make_kunai_or_holster_clip("holster_clip")),
        ("hp_angular", make_tactical_headphone_cup(style="angular_tech")),
        ("hp_star_wing", make_tactical_headphone_cup(style="star_wing")),
        ("hp_cyber_round", make_tactical_headphone_cup(style="cyber_round")),
        ("fob_dogtag", make_dog_tag_or_keychain_fob(style="dog_tag")),
        ("fob_cassette", make_dog_tag_or_keychain_fob(style="cassette")),
        ("fob_grenade", make_dog_tag_or_keychain_fob(style="grenade_pin")),
        ("fob_zippull", make_dog_tag_or_keychain_fob(style="zip_pull")),
        ("med_wolf", make_witcher_or_heraldic_medallion(style="wolf_facet")),
        ("med_cat", make_witcher_or_heraldic_medallion(style="cat_facet")),
        ("med_lynx", make_witcher_or_heraldic_medallion(style="lynx_facet")),
        ("med_e33", make_witcher_or_heraldic_medallion(style="expedition_33")),
        ("med_hk", make_witcher_or_heraldic_medallion(style="hallownest_seal")),
        ("med_yen", make_witcher_or_heraldic_medallion(style="obsidian_star")),
    ]
    for nm, m in tests:
        bb = m.bounding_box()
        dx, dy, dz = bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]
        isl = len(m.decompose())
        assert m.status() == mf.Error.NoError and isl == 1, f"FAILED {nm}: status={m.status()}, isl={isl}"
        print(f"  [OK] {nm:18s}: {dx:5.1f}x{dy:5.1f}x{dz:4.1f} mm | {m.num_tri():6,d} tris | isl={isl}")
    print(f"ALL {len(tests)} TECHWEAR & TACTICAL VARIANTS PASSED!")
