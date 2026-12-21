#!/usr/bin/env python3
"""
High-Resolution Vector/EDT Repousse & Curved Openwork Engine (`sdf_sculpt.py`)
==============================================================================
AutoLab V4 Museum Breakthrough: Replaces coarse colliding hexagonal tube-sticks
with razor-crisp **Euclidean-Distance-Transform (EDT) beveled 3D repousse relief**
and **true `shapely` -> `manifold3d` curved openwork filigree extrusion**!

100% deterministic, zero Tripo, zero bitmap noise, zero voxel blurring!
"""

from __future__ import annotations

import math
from typing import Callable, List, Optional, Sequence, Tuple

import cv2
import manifold3d as mf
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
from shapely.geometry import Polygon
from shapely.ops import unary_union

from cosplaydad.cad.parts import wearable_armor as wa


def edt_bevel_height(
    mask: np.ndarray,
    height_mm: float = 2.0,
    bevel_px: float = 4.0,
    profile: str = "chased",
    smooth_sigma: float = 0.65,
) -> np.ndarray:
    """
    Convert any crisp binary/float `[0..1]` vector motif mask into a silky-smooth,
    razor-beveled metallic repousse relief heightmap in `[0 .. height_mm]`.
      - `chased`:   Crisp flat-topped museum engraving bar w/ taut angled chamfers!
      - `domed`:    Smooth rounded goldsmith jewelry dome (`sqrt` profile).
      - `keel`:     Razor-sharp Gothic/Elven central ridge arris rising linearly to crest!
    """
    b = (mask > 0.5).astype(np.uint8)
    if not b.any():
        return np.zeros(mask.shape, dtype=np.float64)
    dist_in = distance_transform_edt(b)
    t = np.clip(dist_in / max(1.0, float(bevel_px)), 0.0, 1.0)
    if profile == "domed":
        h = np.sqrt(np.maximum(0.0, 1.0 - (1.0 - t) ** 2))
    elif profile == "keel":
        h = t ** 0.85
    else:  # chased (flat-topped museum strapwork w/ crisp beveled walls!)
        h = np.clip(t * 1.15, 0.0, 1.0)
        h = h * h * (3.0 - 2.0 * h)
    out = h * float(height_mm)
    if smooth_sigma > 0:
        out = gaussian_filter(out, sigma=smooth_sigma)
    return out


def recessed_pocket_height(
    mask: np.ndarray,
    depth_mm: float = 1.6,
    bevel_px: float = 3.5,
    smooth_sigma: float = 0.55,
) -> np.ndarray:
    """Carve crisp-beveled architectural shadow pockets (`[-depth_mm .. 0]`)."""
    return -edt_bevel_height(mask, height_mm=depth_mm, bevel_px=bevel_px, profile="chased", smooth_sigma=smooth_sigma)


def voronoi_planished_facets(
    h: int,
    w: int,
    n_sites: int = 380,
    depth_mm: float = 1.15,
    tilt_mm: float = 0.35,
    seed: int = 42,
    wrap_x: bool = False,
) -> np.ndarray:
    """
    TRUE blacksmith planished hammered-iron texture (ZERO blobby wavy bumps!):
    Computes exact nearest (`d1`) and 2nd-nearest (`d2`) Voronoi sites in normalized
    pixel space so each cell is a **slightly tilted flat-ish hammered facet** bounded
    by a crisp polygonal strike ridge (`d2 - d1 -> 0`)!
    """
    rng = np.random.default_rng(seed)
    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    sy = rng.uniform(0, h, size=n_sites).astype(np.float32)
    sx = rng.uniform(0, w, size=n_sites).astype(np.float32)
    tx = rng.uniform(-tilt_mm, tilt_mm, size=n_sites).astype(np.float32)
    ty = rng.uniform(-tilt_mm, tilt_mm, size=n_sites).astype(np.float32)
    cell_scale = math.sqrt((h * w) / max(1.0, float(n_sites)))

    fy = np.repeat(np.arange(h, dtype=np.float32), w)
    fx = np.tile(np.arange(w, dtype=np.float32), h)
    n_pix = h * w
    d1_f = np.full(n_pix, 1e12, dtype=np.float32)
    d2_f = np.full(n_pix, 1e12, dtype=np.float32)
    i1_f = np.zeros(n_pix, dtype=np.int32)
    best_dx = np.zeros(n_pix, dtype=np.float32)
    best_dy = np.zeros(n_pix, dtype=np.float32)

    for k0 in range(0, n_pix, 4096):
        k1 = min(n_pix, k0 + 4096)
        dx = fx[k0:k1, None] - sx[None, :]
        if wrap_x:
            dx = (dx + 0.5 * w) % w - 0.5 * w
        dy = fy[k0:k1, None] - sy[None, :]
        dist2 = dx * dx + dy * dy
        part = np.argpartition(dist2, 1, axis=1)[:, :2]
        rows = np.arange(k1 - k0)
        v0 = dist2[rows, part[:, 0]]
        v1 = dist2[rows, part[:, 1]]
        swap = v1 < v0
        j0 = np.where(swap, part[:, 1], part[:, 0])
        j1 = np.where(swap, part[:, 0], part[:, 1])
        d1_f[k0:k1] = np.sqrt(dist2[rows, j0])
        d2_f[k0:k1] = np.sqrt(dist2[rows, j1])
        i1_f[k0:k1] = j0
        best_dx[k0:k1] = dx[rows, j0]
        best_dy[k0:k1] = dy[rows, j0]

    # Sharp polygonal peen ridge where `d2 - d1` is tiny!
    edge_d = (d2_f - d1_f) / max(1.0, cell_scale * 0.28)
    ridge = np.exp(-((edge_d / 0.55) ** 2))
    # Shallow concave strike bowl + slight planar hammer tilt!
    bowl = (d1_f / max(1.0, cell_scale * 0.55)) ** 1.45
    bowl = np.clip(bowl, 0.0, 1.0)
    plane = (best_dx * tx[i1_f] + best_dy * ty[i1_f]) / max(1.0, cell_scale)
    out = depth_mm * (0.52 * bowl + 0.48 * ridge) + plane - 0.45 * depth_mm
    return out.reshape(h, w).astype(np.float64)


def build_curved_openwork_plate(
    mask_2d: np.ndarray,
    u_vals: np.ndarray,
    v_vals: np.ndarray,
    eval_xyz_nrm_fn: Callable[[float, float], Tuple[np.ndarray, np.ndarray]],
    thickness_mm: float = 3.2,
    bevel_mm: float = 0.75,
    min_contour_area_px: float = 18.0,
    simplify_eps: float = 0.85,
) -> mf.Manifold:
    """
    Convert ANY intricate 2D openwork filigree mask (`mask_2d` `(H, W)` bool/uint8,
    where row `0` = `v_vals[0]` bottom, row `H-1` = `v_vals[1]` top, col `0` = `u_vals[0]`,
    col `W-1` = `u_vals[1]`) into a **100% watertight, beveled, curved 3D `manifold3d`
    openwork shell**!
    NO colliding tubes, NO wire-cage intersections — pure razor-crisp cut-metal filigree!
    """
    H, W = mask_2d.shape
    u0, u1 = float(u_vals[0]), float(u_vals[1])
    v0, v1 = float(v_vals[0]), float(v_vals[1])

    # Extract true nested polygons (outer + holes!) via OpenCV RETR_CCOMP + shapely
    u8 = ((mask_2d > 0).astype(np.uint8)) * 255
    contours, hier = cv2.findContours(u8, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hier is None or not contours:
        return mf.Manifold()

    # Build planar Manifold in `(u_px, v_px)` space with crisp resolution!
    # Map pixel coords directly to world `(u_norm, v_norm)` inside `[0..W] x [0..H]`
    polys_pos: List[List[Tuple[float, float]]] = []
    polys_neg: List[List[Tuple[float, float]]] = []
    h_arr = hier[0]
    for i, cnt in enumerate(contours):
        if len(cnt) < 4 or cv2.contourArea(cnt) < min_contour_area_px:
            continue
        eps = simplify_eps
        approx = cv2.approxPolyDP(cnt, eps, True).reshape(-1, 2)
        if len(approx) < 3:
            continue
        pts = [(float(px) / max(1, W - 1), float(py) / max(1, H - 1)) for px, py in approx]
        if h_arr[i][3] == -1:
            polys_pos.append(wa._ensure_ccw(pts))
        else:
            polys_neg.append(wa._ensure_ccw(pts))

    if not polys_pos:
        return mf.Manifold()

    # Scale into metric-ish 2D plane `(S=100)` so manifold3d triangulates smoothly, then warp!
    S = 100.0
    cs_out = mf.CrossSection([[(x * S, y * S) for x, y in p] for p in polys_pos], mf.FillRule.NonZero)
    if polys_neg:
        cs_in = mf.CrossSection([[(x * S, y * S) for x, y in p] for p in polys_neg], mf.FillRule.NonZero)
        cs = cs_out - cs_in
    else:
        cs = cs_out
    if cs.is_empty():
        return mf.Manifold()

    # Extrude clean solid jewelry slab + slightly narrower chamfered front/back crest bevel!
    cs_bev = cs.offset(-float(bevel_mm) * 0.28)
    slab_mid = mf.Manifold.extrude(cs, float(thickness_mm)).translate([0.0, 0.0, -0.5 * thickness_mm])
    if not cs_bev.is_empty():
        slab_crest = mf.Manifold.extrude(cs_bev, float(thickness_mm) + 1.4).translate([0.0, 0.0, -0.5 * thickness_mm - 0.7])
        slab = slab_mid + slab_crest
    else:
        slab = slab_mid
    if slab.is_empty():
        return mf.Manifold()

    mesh = slab.to_mesh()
    verts = np.asarray(mesh.vert_properties, dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.uint32)
    if verts.ndim != 2 or verts.shape[0] == 0 or tris.ndim != 2 or tris.shape[0] == 0:
        return mf.Manifold()
    verts = verts[:, :3]

    out_v = np.zeros_like(verts)
    for k in range(len(verts)):
        un = verts[k, 0] / S
        vn = verts[k, 1] / S
        dn = verts[k, 2]
        uu = u0 + un * (u1 - u0)
        vv = v0 + vn * (v1 - v0)
        p, n = eval_xyz_nrm_fn(uu, vv)
        out_v[k] = p + dn * n

    return wa._ensure_positive_manifold(out_v, tris)


def sample_heightmap_bilinear(hm: np.ndarray, u_norm: np.ndarray, v_norm: np.ndarray, wrap_u: bool = False) -> np.ndarray:
    """Bilinear sample `(H, W)` heightmap at `u_norm, v_norm in [0..1]`."""
    H, W = hm.shape
    fu = np.asarray(u_norm, dtype=np.float64) * (W - 1)
    fv = np.clip(np.asarray(v_norm, dtype=np.float64), 0.0, 1.0) * (H - 1)
    if wrap_x := wrap_u:
        fu = fu % W
        iu0 = np.floor(fu).astype(np.int64) % W
        iu1 = (iu0 + 1) % W
        wu = fu - np.floor(fu)
    else:
        fu = np.clip(fu, 0.0, W - 1.0001)
        iu0 = np.floor(fu).astype(np.int64)
        iu1 = np.minimum(iu0 + 1, W - 1)
        wu = fu - iu0
    iv0 = np.floor(np.clip(fv, 0.0, H - 1.0001)).astype(np.int64)
    iv1 = np.minimum(iv0 + 1, H - 1)
    wv = fv - iv0
    return (
        (hm[iv0, iu0] * (1 - wu) + hm[iv0, iu1] * wu) * (1 - wv)
        + (hm[iv1, iu0] * (1 - wu) + hm[iv1, iu1] * wu) * wv
    )


def draw_dwarven_step_fret_mask(
    h_px: int,
    w_px: int,
    n_repeats: int = 7,
    stroke_px: int = 16,
) -> np.ndarray:
    """
    Draw a razor-crisp **Museum-Grade Dwarven Square-Key / Interlocking Diagonal Step-Knot**
    binary pattern (`[0, 1]`, solid flat straps with crisp dark shadow recesses — ZERO X-lattice!).
    """
    img = np.zeros((h_px, w_px), dtype=np.uint8)
    # Outer crisp border rails top & bottom
    rail_h = max(6, int(h_px * 0.14))
    img[:rail_h, :] = 255
    img[-rail_h:, :] = 255
    # Inner stepped Dwarven interlocking angular braid!
    y0, y1 = rail_h + int(h_px * 0.08), h_px - rail_h - int(h_px * 0.08)
    ym = (y0 + y1) // 2
    cw = w_px / max(1, n_repeats)
    t = max(4, stroke_px)
    for i in range(n_repeats):
        xa = int(i * cw)
        xb = int((i + 1) * cw)
        xm = (xa + xb) // 2
        q1 = xa + int(cw * 0.25)
        q3 = xa + int(cw * 0.75)
        # Angular interlocking hexagon-diamond Dwarven links w/ crisp over/under break gaps!
        pts1 = np.array([[xa, y0 + 2], [q1, y0 + 2], [q3, y1 - 2], [xb, y1 - 2]], dtype=np.int32)
        pts2 = np.array([[xa, y1 - 2], [q1, y1 - 2], [q3, y0 + 2], [xb, y0 + 2]], dtype=np.int32)
        if i % 2 == 0:
            cv2.polylines(img, [pts2], False, 255, t, lineType=cv2.LINE_AA)
            cv2.polylines(img, [pts1], False, 0, t + 8, lineType=cv2.LINE_AA)
            cv2.polylines(img, [pts1], False, 255, t, lineType=cv2.LINE_AA)
        else:
            cv2.polylines(img, [pts1], False, 255, t, lineType=cv2.LINE_AA)
            cv2.polylines(img, [pts2], False, 0, t + 8, lineType=cv2.LINE_AA)
            cv2.polylines(img, [pts2], False, 255, t, lineType=cv2.LINE_AA)
    return (img > 127).astype(np.float64)


def draw_gothic_lancet_arcade_mask(
    h_px: int,
    w_px: int,
    n_bays: int = 8,
    frame_px: int = 7,
    margin_y: int = 12,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Draw a razor-crisp **Cathedral Gothic Pointed-Arch Lancet Arcade** returning
    `(ribs_mask, pocket_mask)` so mullions pop crisp silver over deeply recessed dark arches!
    """
    ribs = np.zeros((h_px, w_px), dtype=np.uint8)
    pockets = np.zeros((h_px, w_px), dtype=np.uint8)
    bw = w_px / max(1, n_bays)
    yb = margin_y
    yt = h_px - margin_y
    arch_h = int((yt - yb) * 0.42)
    ys_top = yt - arch_h

    for bi in range(n_bays):
        xa = bi * bw + bw * 0.10
        xb = (bi + 1) * bw - bw * 0.10
        xc = 0.5 * (xa + xb)
        hw = 0.5 * (xb - xa)
        # Outer pointed Gothic lancet polygon
        ts = np.linspace(0.0, 1.0, 14)
        poly = [[int(xa), yb], [int(xa), ys_top]]
        for t in ts[1:]:
            poly.append([int(xc - hw * ((1.0 - t) ** 0.72)), int(ys_top + arch_h * (math.sin(0.5 * math.pi * t) ** 0.85))])
        for t in reversed(ts[:-1]):
            poly.append([int(xc + hw * ((1.0 - t) ** 0.72)), int(ys_top + arch_h * (math.sin(0.5 * math.pi * t) ** 0.85))])
        poly.append([int(xb), yb])
        arr = np.array(poly, dtype=np.int32)
        cv2.fillPoly(pockets, [arr], 255)
        cv2.polylines(ribs, [arr], True, 255, frame_px, lineType=cv2.LINE_AA)
        # Central slender mullion + twin sub-arches + top trefoil eyelet!
        ym = int(yb + (ys_top - yb) * 0.68)
        cv2.line(ribs, (int(xc), yb), (int(xc), ym), 255, max(3, frame_px - 2), lineType=cv2.LINE_AA)
        for sgn in (-1.0, 1.0):
            pts_sub = np.array([
                [int(xc), ym],
                [int(xc + sgn * hw * 0.46), int(ym + arch_h * 0.34)],
                [int(xc + sgn * hw * 0.96), int(ys_top * 0.88 + yb * 0.12)],
            ], dtype=np.int32)
            cv2.polylines(ribs, [pts_sub], False, 255, max(3, frame_px - 2), lineType=cv2.LINE_AA)
        rc = max(4, int(hw * 0.34))
        cv2.circle(ribs, (int(xc), int(ys_top + arch_h * 0.34)), rc, 255, max(3, frame_px - 2), lineType=cv2.LINE_AA)

    return (ribs > 127).astype(np.float64), (pockets > 127).astype(np.float64)


def draw_elven_tiara_openwork_mask(h_px: int = 560, w_px: int = 840) -> np.ndarray:
    """
    R9 Masterpiece: Supersampled **Lothlorien / Rivendell Openwork Elven Diadem**
    with generous top headroom (ZERO guillotine clipping of spire or crescent peaks!),
    razor-smooth closed tapering gothic-botanical arches, delicate vine scrolls,
    and ~52% luminous pierced negative space!
    Row `0` = brow bottom (`v=0`), Row `H-1` = tall margin above spire apex (`v=1`)!
    """
    # Draw cleanly in canonical (480 x 680) coordinate frame then scale crisply to (h_px, w_px)!
    ch, cw = 480, 680
    img = np.zeros((ch, cw), dtype=np.uint8)
    cx = cw * 0.5

    def _bez(p0, p1, p2, p3, n=48) -> np.ndarray:
        ts = np.linspace(0.0, 1.0, n)[:, None]
        pts = ((1 - ts) ** 3) * np.array(p0) + 3 * ((1 - ts) ** 2) * ts * np.array(p1) + 3 * (1 - ts) * (ts ** 2) * np.array(p2) + (ts ** 3) * np.array(p3)
        return np.round(pts).astype(np.int32)

    def _draw_sym(pts_r: np.ndarray, thick: int):
        pts_l = pts_r.copy()
        pts_l[:, 0] = int(cw) - pts_l[:, 0]
        cv2.polylines(img, [pts_r], False, 255, thick, lineType=cv2.LINE_AA)
        cv2.polylines(img, [pts_l], False, 255, thick, lineType=cv2.LINE_AA)

    def _leaf_sym(p_base, p_tip, w_max: float):
        v = np.array(p_tip, dtype=np.float64) - np.array(p_base, dtype=np.float64)
        L = max(1.0, float(np.linalg.norm(v)))
        t = v / L
        n = np.array([-t[1], t[0]])
        ts = np.linspace(0.0, 1.0, 18)
        side1 = [np.array(p_base) + v * s + n * w_max * (math.sin(math.pi * s) ** 0.72) for s in ts]
        side2 = [np.array(p_base) + v * s - n * w_max * (math.sin(math.pi * s) ** 0.72) for s in reversed(ts)]
        poly_r = np.round(np.vstack(side1 + side2)).astype(np.int32)
        poly_l = poly_r.copy()
        poly_l[:, 0] = int(cw) - poly_l[:, 0]
        cv2.fillPoly(img, [poly_r], 255)
        cv2.fillPoly(img, [poly_l], 255)

    # 1. Sweeping continuous V-brow foundation collar (cleanly fuses into mask rim!)
    _draw_sym(_bez((cx, 8), (cx + 80, 38), (cx + 198, 72), (cx + 332, 82), 48), 22)
    _draw_sym(_bez((cx, 32), (cx + 82, 60), (cx + 196, 92), (cx + 324, 98), 44), 9)

    # 2. Majestic tall UNCLIPPED Central Rivendell Pointed Lotus Spire (`y: 12 -> 436`, 44px clean headroom!)
    _draw_sym(_bez((cx, 18), (cx + 128, 126), (cx + 90, 294), (cx, 424), 52), 14)
    _draw_sym(_bez((cx, 28), (cx + 78, 128), (cx + 58, 266), (cx, 376), 44), 10)
    _draw_sym(_bez((cx, 48), (cx + 38, 134), (cx + 30, 236), (cx, 326), 36), 8)
    cv2.line(img, (int(cx), 16), (int(cx), 418), 255, 9, lineType=cv2.LINE_AA)
    _leaf_sym((cx, 378), (cx, 444), 11.5)

    # 3. Graceful intertwined ogival cross-ribs
    _draw_sym(_bez((cx, 108), (cx + 42, 168), (cx + 68, 236), (cx + 102, 304), 36), 9)
    _draw_sym(_bez((cx + 96, 58), (cx + 58, 146), (cx + 26, 212), (cx, 302), 36), 9)
    _draw_sym(_bez((cx + 48, 82), (cx + 96, 152), (cx + 128, 206), (cx + 162, 294), 36), 9)

    # 4. Closed Secondary Sweeping Pointed Star-Spire Arches (`y=346`, clean closed pointed tip!)
    _draw_sym(_bez((cx + 76, 68), (cx + 158, 126), (cx + 174, 240), (cx + 164, 344), 40), 12)
    _draw_sym(_bez((cx + 234, 98), (cx + 198, 178), (cx + 180, 256), (cx + 164, 344), 38), 11)
    _leaf_sym((cx + 164, 322), (cx + 164, 368), 8.5)

    # 5. Sweeping Lateral Diadem Arch bridging smoothly into Temple Wing Root
    _draw_sym(_bez((cx + 178, 98), (cx + 242, 196), (cx + 286, 210), (cx + 324, 88), 44), 12)
    _draw_sym(_bez((cx + 204, 140), (cx + 248, 240), (cx + 286, 244), (cx + 308, 152), 38), 9)
    _leaf_sym((cx + 252, 204), (cx + 266, 260), 8.0)

    # 6. Delicate Botanical Vine Scrolls & Lotus Buds inside airy bays
    for p0, p1, p2, p3 in [
        ((cx + 22, 114), (cx + 52, 154), (cx + 36, 192), (cx + 58, 216)),
        ((cx + 56, 168), (cx + 96, 198), (cx + 80, 242), (cx + 106, 262)),
        ((cx + 124, 124), (cx + 152, 164), (cx + 132, 208), (cx + 150, 228)),
        ((cx + 198, 116), (cx + 234, 158), (cx + 254, 156), (cx + 276, 118)),
        ((cx + 220, 154), (cx + 254, 198), (cx + 276, 188), (cx + 294, 148)),
    ]:
        _draw_sym(_bez(p0, p1, p2, p3, 28), 6)
    _leaf_sym((cx + 22, 196), (cx + 42, 252), 9.0)
    _leaf_sym((cx + 76, 226), (cx + 88, 282), 8.0)
    _leaf_sym((cx + 134, 188), (cx + 144, 244), 8.0)
    _leaf_sym((cx + 228, 162), (cx + 250, 208), 7.5)

    scaled = cv2.resize(img, (w_px, h_px), interpolation=cv2.INTER_CUBIC)
    return scaled > 110


def draw_elven_cheek_botanical_mask(h_px: int = 360, w_px: int = 640) -> np.ndarray:
    """
    Draw delicate symmetrical **Lothlorien Acanthus Vine & Eyelid Filigree Relief**
    in `(u=theta[-78..78], v=shell_v[0..1])` keeping central cheekbones mirror-smooth!
    """
    img = np.zeros((h_px, w_px), dtype=np.uint8)
    cx = w_px * 0.5

    def _bez(p0, p1, p2, p3, n=28):
        ts = np.linspace(0.0, 1.0, n)[:, None]
        return np.round(((1 - ts) ** 3) * np.array(p0) + 3 * ((1 - ts) ** 2) * ts * np.array(p1) + 3 * (1 - ts) * (ts ** 2) * np.array(p2) + (ts ** 3) * np.array(p3)).astype(np.int32)

    def _sym(pts_r, thk):
        pts_l = pts_r.copy(); pts_l[:, 0] = int(w_px) - pts_l[:, 0]
        cv2.polylines(img, [pts_r], False, 255, thk, lineType=cv2.LINE_AA)
        cv2.polylines(img, [pts_l], False, 255, thk, lineType=cv2.LINE_AA)

    def _leaf(pb, pt, w_m):
        v = np.array(pt, float) - np.array(pb, float)
        t = v / max(1.0, np.linalg.norm(v))
        n = np.array([-t[1], t[0]])
        ts = np.linspace(0.0, 1.0, 14)
        s1 = [np.array(pb) + v * s + n * w_m * (math.sin(math.pi * s) ** 0.72) for s in ts]
        s2 = [np.array(pb) + v * s - n * w_m * (math.sin(math.pi * s) ** 0.72) for s in reversed(ts)]
        pr = np.round(np.vstack(s1 + s2)).astype(np.int32)
        pl = pr.copy(); pl[:, 0] = int(w_px) - pl[:, 0]
        cv2.fillPoly(img, [pr], 255); cv2.fillPoly(img, [pl], 255)

    # Graceful upper-brow sweeping botanical S-scroll vine (mirror smooth cheek below!)
    _sym(_bez((cx + 10, 224), (cx + 76, 290), (cx + 168, 296), (cx + 258, 240)), 9)
    _sym(_bez((cx + 42, 260), (cx + 114, 336), (cx + 188, 344), (cx + 216, 290)), 6)
    _sym(_bez((cx + 22, 304), (cx + 78, 344), (cx + 122, 342), (cx + 150, 312)), 5)
    _leaf((cx + 124, 286), (cx + 166, 316), 9.0)
    _leaf((cx + 68, 262), (cx + 102, 294), 7.5)

    # Graceful sweeping outer-cheek acanthus vine spray curving UP from jaw point (`cx+145, 22`) to temple!
    _sym(_bez((cx + 146, 22), (cx + 206, 94), (cx + 254, 154), (cx + 292, 268)), 8)
    _sym(_bez((cx + 186, 52), (cx + 228, 72), (cx + 242, 110), (cx + 216, 134)), 5)
    # 4 lush graceful upward-sweeping acanthus leaves hugging the vine (leaving cheekbone mirror-pure!)
    _leaf((cx + 158, 42), (cx + 188, 108), 11.5)
    _leaf((cx + 188, 92), (cx + 214, 156), 13.0)
    _leaf((cx + 218, 138), (cx + 238, 206), 12.5)
    _leaf((cx + 248, 184), (cx + 266, 248), 11.0)
    # Delicate temple swirl curl right before wing root
    _sym(_bez((cx + 228, 224), (cx + 266, 212), (cx + 286, 244), (cx + 262, 268)), 5)
    return img > 127
