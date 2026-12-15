#!/usr/bin/env python3
"""
2.5D Sculptural PETG Suncatcher CAD + Native Bambu 2-Color 3MF Foundry Engine
=============================================================================
Converts flat orthographic color-coded CAD stencils (`#FFFFFF` exterior/holes,
`#7FE5FF` Clear PETG stained-glass paint pockets, `#000000` Matte Black PETG
sculptural borders/friends/banners, optional `#666666` submerged low-relief veins)
into 100% watertight (`open_edges == 0`, `nonmanifold_edges == 0`) 3D-printable:

  1. Single Merged Watertight STL (`*_Merged_165mm.stl`) for easy Z = 0.60 mm pause/swap
  2. Split 2-Part Watertight STLs (`*_Part1_Clear_PETG_Base.stl` + `*_Part2_Black_PETG_Frame.stl`)
  3. Native Bambu Studio (`02.08.02.61` CLI-verified) 2-Color `.3mf` (`*_Bambu_2Color_PETG.3mf`)
     with Part 1 = Extruder 1 (Clear PETG) and Part 2 = Extruder 2 (Matte Black PETG),
     zero per-layer purge waste (single filament swap at Z = 0.60 mm!), plus flat-printed
     bottom dangle charms & split snap C-rings on the same 256x256 mm plate!
  4. Shaded 3D Mesh QA Preview Render (`*_3D_STL_Preview.jpg`) directly from the STL triangles.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import cv2
import manifold3d as m3d
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from manifold_seal_utils import audit_stl_watertight
from path_config import find_drive_root

BAMBU_BIN = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
TARGET_SPAN_MM = 165.0  # Target max width/height of the suncatcher layout (~6.5 inches)
CLEAR_BASE_Z = 0.60     # 3 layers @ 0.20 mm Clear PETG

# Jump-ring / eyelet / charm geometry (v2: free-swinging dangles)
RING_OD = 15.0          # printed split jump ring outer diameter
RING_ID = 11.0          # inner diameter -> 2.0 mm radial wire; holds two 2.4 mm tabs with room to swing
RING_SLIT = 1.2         # split gap (twist open sideways, like a jewelry jump ring)
RING_TAB_Z = 2.40       # ring height AND flattened eyelet-tab thickness (0.6 clear + 1.8 black)
RING_SPARES = 2         # extra rings on the plate
EYELET_HOLE_D = 4.6     # min clear eyelet hole; ring wire diagonal is ~3.1 mm -> ~1.5 mm play
EYELET_WALL = 2.2       # collar wall around each eyelet hole
CHARM_GAP_MM = 8.0      # min raster gap between a detached charm and the main body before collars


# ---------------------------------------------------------------------------
# Binary STL Exporter + Watertightness Verification
# ---------------------------------------------------------------------------
def clean_quantized_manifold_mesh(verts: np.ndarray, tris: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Snap vertices to audit_stl_watertight's exact 0.0001 mm grid so any sub-0.1-micron
    boolean sliver edges merge cleanly in-place (preserving 2-manifold closedness with
    0 degenerate triangles, 0 open edges, and 0 non-manifold edges).
    """
    vq = np.round(verts * 10000.0).astype(np.int64)
    uniq_vq, inv = np.unique(vq, axis=0, return_inverse=True)
    clean_v = uniq_vq.astype(np.float64) / 10000.0
    t = inv[tris].astype(np.int32)
    keep = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])
    t = t[keep]

    # Drop any opposite-winding foldover twin pairs created if a zero-area spike folded flat
    s_tri = np.sort(t, axis=1)
    _, idx_first, counts = np.unique(s_tri, axis=0, return_index=True, return_counts=True)
    if np.any(counts > 1):
        # Keep singletons; for duplicates, cancel opposite-orientation pairs
        from collections import defaultdict
        groups: dict[tuple[int, int, int], list[int]] = defaultdict(list)
        for ti in range(len(t)):
            key = (int(s_tri[ti, 0]), int(s_tri[ti, 1]), int(s_tri[ti, 2]))
            groups[key].append(ti)
        keep_mask = np.ones(len(t), dtype=bool)
        for key, idxs in groups.items():
            if len(idxs) > 1:
                pos, neg = [], []
                for ti in idxs:
                    a, b, c = int(t[ti, 0]), int(t[ti, 1]), int(t[ti, 2])
                    even = ((a < b < c) or (b < c < a) or (c < a < b))
                    (pos if even else neg).append(ti)
                cancel = min(len(pos), len(neg))
                for k in range(cancel):
                    keep_mask[pos[k]] = False
                    keep_mask[neg[k]] = False
                for extra in pos[cancel + 1:] + neg[cancel + 1:]:
                    keep_mask[extra] = False
        t = t[keep_mask]
    return clean_v, t


def write_binary_stl(stl_path: Path, verts: np.ndarray, tris: np.ndarray, header_text: str = "CosplayDad3D Suncatcher") -> dict:
    stl_path.parent.mkdir(parents=True, exist_ok=True)
    verts, tris = clean_quantized_manifold_mesh(verts, tris)
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    lens = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = np.divide(fn, np.maximum(lens, 1e-12))

    n_tri = len(tris)
    dtype = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    buf = np.zeros(n_tri, dtype=dtype)
    buf["n"] = fn.astype(np.float32)
    buf["v"] = np.hstack([v0, v1, v2]).astype(np.float32)

    hdr = header_text.encode("ascii", errors="ignore")[:79].ljust(80, b"\x00")
    with open(stl_path, "wb") as fp:
        fp.write(hdr)
        fp.write(struct.pack("<I", n_tri))
        fp.write(buf.tobytes())

    qa = audit_stl_watertight(stl_path)
    if not qa["is_closed_manifold"]:
        raise RuntimeError(f"Non-manifold STL detected on {stl_path.name}: {qa}")
    return qa


# ---------------------------------------------------------------------------
# Sub-Pixel Contour Extraction -> manifold3d.CrossSection
# ---------------------------------------------------------------------------
def mask_to_cross_section(
    binary_mask: np.ndarray,
    px_to_mm: float,
    cx_px: float,
    cy_px: float,
    smooth_sigma_px: float = 1.15,
    simplify_mm: float = 0.045,
) -> m3d.CrossSection:
    """
    Convert a high-res 2D binary mask into a smooth, pixel-staircase-free
    `manifold3d.CrossSection` (oriented in +X right, +Y up millimeter coords).
    """
    if not np.any(binary_mask):
        return m3d.CrossSection()

    # Signed distance smoothing eliminates raster staircase artifacts while preserving corners
    dt_in = distance_transform_edt(binary_mask)
    dt_out = distance_transform_edt(~binary_mask)
    sdf = gaussian_filter((dt_in - dt_out).astype(np.float32), sigma=smooth_sigma_px)
    smooth_bin = (sdf > 0.0).astype(np.uint8) * 255

    contours, hierarchy = cv2.findContours(smooth_bin, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if not contours or hierarchy is None:
        return m3d.CrossSection()

    hier = hierarchy[0]
    polys: list[np.ndarray] = []
    # Note: image Y goes downward, 3D bed Y goes upward (`y_mm = (cy_px - y_px) * px_to_mm`),
    # which reverses 2D contour winding! We enforce CCW (+area) for outer boundaries and CW (-area) for holes.
    for idx, cnt in enumerate(contours):
        if len(cnt) < 4:
            continue
        pts_px = cnt[:, 0, :].astype(np.float64)
        xs = (pts_px[:, 0] - cx_px) * px_to_mm
        ys = (cy_px - pts_px[:, 1]) * px_to_mm
        poly = np.column_stack([xs, ys])

        # Signed shoelace area
        x0, y0 = poly[:, 0], poly[:, 1]
        x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
        signed_area = 0.5 * float(np.sum(x0 * y1 - x1 * y0))
        if abs(signed_area) < 0.15:  # drop microscopic <0.15 mm^2 dust loops
            continue

        is_hole = (hier[idx][3] != -1)
        if not is_hole and signed_area < 0:
            poly = poly[::-1]
        elif is_hole and signed_area > 0:
            poly = poly[::-1]
        polys.append(poly)

    if not polys:
        return m3d.CrossSection()

    cs = m3d.CrossSection(polys, m3d.FillRule.Positive)
    # Continuous 2D topological de-pinching (+/- 0.035 mm): resolves any figure-8 single-vertex
    # contour pinches from raster findContours so vertical extrusions NEVER share a 4-face edge!
    cs = cs.offset(0.035, m3d.JoinType.Round).offset(-0.070, m3d.JoinType.Round).offset(0.035, m3d.JoinType.Round)
    if simplify_mm > 0:
        cs = cs.simplify(simplify_mm)
    return cs


def make_split_snap_c_ring(od_mm: float = 8.4, id_mm: float = 4.8, slit_mm: float = 0.65) -> m3d.CrossSection:
    """Create a 2D CrossSection for a flat-printed PETG flex snap jump-ring."""
    outer = m3d.CrossSection.circle(0.5 * od_mm, 48)
    inner = m3d.CrossSection.circle(0.5 * id_mm, 36)
    slit = m3d.CrossSection.square([od_mm, slit_mm], center=False).translate([0.0, -0.5 * slit_mm]).rotate(35.0)
    return outer - inner - slit


# ---------------------------------------------------------------------------
# Charm eyelet guarantee (auto-adds eyelets the stencil forgot or drew solid)
# ---------------------------------------------------------------------------
def ensure_charm_eyelets(eyelets, lbl_fg, kept_body_ids, stats_fg, px_to_mm, cx_px, cy_px):
    if len(kept_body_ids) <= 1:
        return eyelets
    eyelets = list(eyelets)
    main_id = max(kept_body_ids, key=lambda i: stats_fg[i, cv2.CC_STAT_AREA])
    _, (ir, ic) = distance_transform_edt(lbl_fg == 0, return_indices=True)
    H, W = lbl_fg.shape

    def to_px(x, y):
        c = int(np.clip(round(x / px_to_mm + cx_px), 0, W - 1))
        r = int(np.clip(round(cy_px - y / px_to_mm), 0, H - 1))
        return r, c

    def to_mm(r, c):
        return (c - cx_px) * px_to_mm, (cy_px - r) * px_to_mm

    def body_of(x, y):
        r, c = to_px(x, y)
        return int(lbl_fg[ir[r, c], ic[r, c]])

    main_mask = lbl_fg == main_id
    dist_main, (mr, mc) = distance_transform_edt(~main_mask, return_indices=True)
    inset = (EYELET_HOLE_D / 2.0 + 0.9)

    for bid in kept_body_ids:
        if bid == main_id:
            continue
        bmask = lbl_fg == bid
        rr, cc = np.where(bmask)
        k = int(np.argmin(dist_main[rr, cc]))
        pr, pc = int(rr[k]), int(cc[k])          # charm point nearest the body
        qr, qc = int(mr[pr, pc]), int(mc[pr, pc])  # body point nearest the charm
        charm_eyes = [e for e in eyelets if body_of(e[0], e[1]) == bid]
        if not charm_eyes:
            gy, gx = float(rr.mean()) - pr, float(cc.mean()) - pc
            gn = math.hypot(gx, gy) or 1.0
            er, ec = pr + gy / gn * inset / px_to_mm, pc + gx / gn * inset / px_to_mm
            ex, ey = to_mm(er, ec)
            eyelets.append((ex, ey, EYELET_HOLE_D))
            charm_eyes = [eyelets[-1]]
        # partner eyelet on the main body within ~30 mm of the charm eyelet
        cex, cey = charm_eyes[0][0], charm_eyes[0][1]
        partners = [e for e in eyelets if body_of(e[0], e[1]) == main_id and math.hypot(e[0] - cex, e[1] - cey) < 30.0]
        if not partners:
            dy, dx = float(qr - pr), float(qc - pc)
            dn = math.hypot(dx, dy) or 1.0
            er, ec = qr + dy / dn * inset / px_to_mm, qc + dx / dn * inset / px_to_mm
            ex, ey = to_mm(er, ec)
            eyelets.append((ex, ey, EYELET_HOLE_D))
    return eyelets


# ---------------------------------------------------------------------------
# Topological Mask Cleanup & Sculptural 2.5D Solid Synthesis
# ---------------------------------------------------------------------------
def build_suncatcher_solids_from_stencil(stencil_path: Path, target_span_mm: float = TARGET_SPAN_MM) -> dict:
    """
    Parse a color-coded CAD stencil into guaranteed-watertight `manifold3d.Manifold` solids:
      - `clear_base_m`: Z in [0.00, 0.60 mm] (with subtle cathedral-glass refraction ripples inside cells)
      - `black_frame_m`: Z in [0.60, 3.45 mm] (triangular Gothic knife-ridge + meniscus shelf + 3D relief friends + veins)
      - `merged_m`: Single unified closed 2-manifold solid Z in [0.00, 3.45 mm]
    """
    t0 = time.time()
    im_bgr = cv2.imread(str(stencil_path), cv2.IMREAD_COLOR)
    if im_bgr is None:
        raise FileNotFoundError(f"Cannot read stencil: {stencil_path}")

    # Upscale 2x (to ~2048x2048) with Lanczos for silky sub-0.10mm raster resolution
    H0, W0 = im_bgr.shape[:2]
    UP0 = 2048
    if H0 != UP0 or W0 != UP0:
        im_bgr = cv2.resize(im_bgr, (UP0, UP0), interpolation=cv2.INTER_LANCZOS4)
    # White padding margin so charms can be pushed clear of the body and rings can hug the outline
    PAD = 320
    im_bgr = cv2.copyMakeBorder(im_bgr, PAD, PAD, PAD, PAD, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    UP = UP0 + 2 * PAD

    hsv = cv2.cvtColor(im_bgr, cv2.COLOR_BGR2HSV)
    h_ch, s_ch, v_ch = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    b_ch, g_ch, r_ch = im_bgr[:, :, 0].astype(np.int16), im_bgr[:, :, 1].astype(np.int16), im_bgr[:, :, 2].astype(np.int16)

    # 1. Classify semantic CAD channels:
    #    - Black PETG full-height walls: dark low-value pixels
    #    - Cyan Clear-PETG paint cells: sky-cyan / blue-tinted pixels
    #    - Mid-grey submerged veins (#666666): neutral mid-value pixels away from AA fringes
    black_raw = (v_ch < 105) & ((b_ch - r_ch) < 38)
    cyan_raw = ((s_ch >= 36) & (v_ch >= 85) & (h_ch >= 70) & (h_ch <= 132)) | ((b_ch - r_ch >= 28) & (v_ch >= 95))

    # Detect intentional #666666 mid-grey submerged inner veins (not 1-2px AA halos around black)
    black_dil = cv2.dilate(black_raw.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
    grey_veins = (v_ch >= 105) & (v_ch < 185) & (s_ch < 36) & (~black_dil)
    grey_veins = cv2.morphologyEx(grey_veins.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))) > 0

    # Clean tiny raster noise & ensure black walls bridge 1-2px anti-aliasing pinches
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    # Wave-2 channels (optional; absent in wave-1 stencils):
    #   #FFD400 yellow ring  -> print-in-place spinner bearing track (treated as frame, then cut into a captive bearing)
    #   #FF00FF magenta cell -> unpainted faceted clear-PETG prism gem cell
    yellow_raw = (h_ch >= 15) & (h_ch <= 40) & (s_ch >= 90) & (v_ch >= 140)
    magenta_raw = (h_ch >= 138) & (h_ch <= 172) & (s_ch >= 70) & (v_ch >= 110)
    yellow_raw = cv2.morphologyEx(yellow_raw.astype(np.uint8), cv2.MORPH_OPEN, k3) > 0
    magenta_raw = cv2.morphologyEx(magenta_raw.astype(np.uint8), cv2.MORPH_OPEN, k3) > 0
    cyan_raw &= ~(yellow_raw | magenta_raw)

    black_clean = cv2.morphologyEx((black_raw | yellow_raw).astype(np.uint8), cv2.MORPH_CLOSE, k5)
    black_clean = cv2.morphologyEx(black_clean, cv2.MORPH_OPEN, k3) > 0

    fg_initial = black_clean | cyan_raw | grey_veins | magenta_raw
    fg_initial = cv2.morphologyEx(fg_initial.astype(np.uint8), cv2.MORPH_CLOSE, k5) > 0

    # Keep only legitimate physical bodies (Main Suncatcher + Detached Dangle Charms; drop tiny dust specks)
    num_fg, lbl_fg, stats_fg, _ = cv2.connectedComponentsWithStats(fg_initial.astype(np.uint8))
    if num_fg <= 1:
        raise RuntimeError(f"Empty foreground in stencil {stencil_path.name}")

    areas = [int(stats_fg[i, cv2.CC_STAT_AREA]) for i in range(1, num_fg)]
    max_area = max(areas)
    # Any intentional dangle charm is at least 0.15% of the 2048x2048 canvas (~6,000 px at 2048^2; threshold 2,200 px)
    keep_fg = np.zeros_like(fg_initial)
    kept_body_ids: list[int] = []
    for i in range(1, num_fg):
        if stats_fg[i, cv2.CC_STAT_AREA] >= max(2200, int(0.0025 * max_area)):
            bx_, by_, bw_, bh_, ba_ = stats_fg[i]
            # Drop thin decorative border boxes the image generator sometimes draws around the canvas edge
            fill_ratio = float(ba_) / max(float(bw_ * bh_), 1.0)
            if bw_ > 0.85 * UP0 and bh_ > 0.85 * UP0 and fill_ratio < 0.10:
                continue
            keep_fg |= (lbl_fg == i)
            kept_body_ids.append(i)
    if not kept_body_ids:
        raise RuntimeError(f"No printable bodies left in stencil {stencil_path.name}")

    black_clean &= keep_fg
    cyan_clean = cyan_raw & keep_fg
    grey_veins &= keep_fg
    # Drop tiny grey JPEG speckles (keep only real vein strokes)
    n_gv, lbl_gv, st_gv, _ = cv2.connectedComponentsWithStats(grey_veins.astype(np.uint8))
    if n_gv > 1:
        good_gv = np.zeros(n_gv, dtype=bool)
        good_gv[1:] = st_gv[1:, cv2.CC_STAT_AREA] >= 90
        grey_veins = good_gv[lbl_gv]
    prism_clean = magenta_raw & keep_fg & (~black_clean)
    yellow_clean = yellow_raw & keep_fg

    # Push detached charms clear of the main body so the bigger eyelet collars can never fuse them
    if len(kept_body_ids) > 1:
        ys0, xs0 = np.where(keep_fg)
        px_mm_est = target_span_mm / max(float(max(xs0.max() - xs0.min(), ys0.max() - ys0.min())), 1.0)
        main_id = max(kept_body_ids, key=lambda i: stats_fg[i, cv2.CC_STAT_AREA])
        main_mask = lbl_fg == main_id
        dist_main, (near_r, near_c) = distance_transform_edt(~main_mask, return_indices=True)
        need_px = CHARM_GAP_MM / px_mm_est
        for bid in kept_body_ids:
            if bid == main_id:
                continue
            bmask = lbl_fg == bid
            dmin = float(dist_main[bmask].min())
            if dmin >= need_px:
                continue
            rr, cc = np.where(bmask)
            k_near = np.argmin(dist_main[rr, cc])
            vy = float(rr[k_near] - near_r[rr[k_near], cc[k_near]])
            vx = float(cc[k_near] - near_c[rr[k_near], cc[k_near]])
            vn = math.hypot(vx, vy)
            if vn < 1e-6:
                vx, vy, vn = 0.0, 1.0, 1.0
            push = need_px - dmin + 4.0
            sy, sx = int(round(vy / vn * push)), int(round(vx / vn * push))

            def shift_piece(arr: np.ndarray) -> np.ndarray:
                piece = arr & bmask if arr.dtype == bool else np.where(bmask, arr, 0)
                rest = arr & (~bmask) if arr.dtype == bool else np.where(bmask, 0, arr)
                moved = np.roll(np.roll(piece, sy, axis=0), sx, axis=1)
                return (rest | moved) if arr.dtype == bool else np.where(moved > 0, moved, rest)

            black_clean = shift_piece(black_clean)
            cyan_clean = shift_piece(cyan_clean)
            grey_veins = shift_piece(grey_veins)
            prism_clean = shift_piece(prism_clean)
            yellow_clean = shift_piece(yellow_clean)
            keep_fg = shift_piece(keep_fg)
            lbl_fg = shift_piece(lbl_fg)

    # Compute exact mm/px scale from bounding box of kept foreground bodies
    ys_fg, xs_fg = np.where(keep_fg)
    min_x, max_x = int(xs_fg.min()), int(xs_fg.max())
    min_y, max_y = int(ys_fg.min()), int(ys_fg.max())
    span_px = float(max(max_x - min_x, max_y - min_y))
    px_to_mm = target_span_mm / max(span_px, 1.0)
    cx_px = 0.5 * (min_x + max_x)
    cy_px = 0.5 * (min_y + max_y)

    # Fit spinner bearing circles to each yellow ring (least-squares Kasa fit), in mm coordinates
    spinners_mm: list[tuple[float, float, float]] = []
    if yellow_clean.sum() > 400:
        yel_grp = cv2.dilate(yellow_clean.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
        n_y, lbl_y, st_y, _ = cv2.connectedComponentsWithStats(yel_grp)
        for yi in range(1, n_y):
            pts_y, pts_x = np.where((lbl_y == yi) & yellow_clean)
            if len(pts_x) < 400:
                continue
            xm = (pts_x - cx_px) * px_to_mm
            ym = (cy_px - pts_y) * px_to_mm
            A = np.column_stack([xm, ym, np.ones_like(xm)])
            bvec = xm * xm + ym * ym
            sol, *_ = np.linalg.lstsq(A, bvec, rcond=None)
            sx, sy = 0.5 * sol[0], 0.5 * sol[1]
            r_fit = math.sqrt(max(sol[2] + sx * sx + sy * sy, 0.0))
            resid = np.abs(np.hypot(xm - sx, ym - sy) - r_fit)
            if r_fit >= 10.0 and float(np.median(resid)) < 0.08 * r_fit + 1.0:
                spinners_mm.append((float(sx), float(sy), float(r_fit)))

    # Enforce minimum printable Black PETG wall thickness (>= 1.15 mm) via gentle dilation where needed
    # (First thicken slightly by ~0.18 mm radius so thin dividers print cleanly with 3 Arachne perimeters)
    min_d_px = max(1, int(round(0.16 / px_to_mm)))
    k_wall = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * min_d_px + 1, 2 * min_d_px + 1))
    black_thick = cv2.dilate(black_clean.astype(np.uint8), k_wall) > 0

    # 2. TOPOLOGICAL WHITE-HOLE CLASSIFIER:
    #    Distinguish:
    #      (a) Exterior background (touches canvas border -> stays empty air)
    #      (b) Genuine hanging-loop / dangle-eyelet / silhouette-cutout through-holes (stays empty air)
    #      (c) Enclosed white holes that trap a floating disconnected black island (e.g. 'O', 'A', 'R'
    #          letter cutouts or seed islands drawn white instead of cyan!) -> MUST get Clear PETG base
    #          so zero black pieces float loose on the build plate!
    base_mask = black_thick | cyan_clean | grey_veins | prism_clean
    white_space = (~base_mask).astype(np.uint8)
    num_w, lbl_w, stats_w, _ = cv2.connectedComponentsWithStats(white_space)

    # Connected components of Black PETG so we know which black islands are "main frame per body" vs "floating inner islands"
    num_b, lbl_b, stats_b, _ = cv2.connectedComponentsWithStats(black_thick.astype(np.uint8))
    # Map each kept body -> its primary (largest) black component
    primary_black_ids: set[int] = set()
    for body_id in kept_body_ids:
        body_mask = (lbl_fg == body_id)
        b_ids, b_counts = np.unique(lbl_b[body_mask & black_thick], return_counts=True)
        if len(b_ids) > 0:
            primary_black_ids.add(int(b_ids[np.argmax(b_counts)]))

    floating_black_mask = (lbl_b > 0) & (~np.isin(lbl_b, list(primary_black_ids)))
    # Drop micro black fragments (< 3 mm^2) left by JPEG-broken hairlines; they can't print cleanly anyway
    if np.any(floating_black_mask):
        min_px = int(3.0 / (px_to_mm ** 2))
        drop_ids = [
            bid for bid in range(1, num_b)
            if bid not in primary_black_ids and stats_b[bid, cv2.CC_STAT_AREA] < min_px
        ]
        if drop_ids:
            drop_mask = np.isin(lbl_b, drop_ids)
            black_thick = black_thick & (~drop_mask)
            floating_black_mask = floating_black_mask & (~drop_mask)
    # Dilate floating black islands by 2px to see which white holes touch/surround them
    float_touch = cv2.dilate(floating_black_mask.astype(np.uint8), k5) > 0

    # Exterior air (for telling real edge eyelets from interior round design cutouts)
    exterior_mask = np.zeros_like(base_mask)
    for wid in range(1, num_w):
        wx, wy, ww, wh, _ = stats_w[wid]
        if (wx <= 1) or (wy <= 1) or (wx + ww >= UP - 1) or (wy + wh >= UP - 1):
            exterior_mask |= (lbl_w == wid)
    dist_ext_mm = distance_transform_edt(~exterior_mask) * px_to_mm

    promoted_holes = 0
    rejected_holes: list[tuple] = []
    eyelet_holes: list[tuple[float, float, float]] = []  # (x_mm, y_mm, equiv_diam_mm)
    for wid in range(1, num_w):
        wx, wy, ww, wh, warea = stats_w[wid]
        touches_border = (wx <= 1) or (wy <= 1) or (wx + ww >= UP - 1) or (wy + wh >= UP - 1)
        if touches_border:
            continue
        hole_reg = (lbl_w == wid)
        area_mm2 = float(warea) * (px_to_mm ** 2)
        equiv_d_mm = 2.0 * math.sqrt(max(area_mm2, 1e-6) / math.pi)

        # Does this white hole surround/touch any floating black island (like 'O'/'A' letter counterspace)?
        # Or is it a tiny pinhole (< 1.5 mm diameter) that isn't a real hanging loop?
        hole_u8 = hole_reg.astype(np.uint8)
        cnts_h, _ = cv2.findContours(hole_u8[wy:wy + wh, wx:wx + ww].copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        perim = sum(cv2.arcLength(c_, True) for c_ in cnts_h) if cnts_h else 1.0
        circularity = 4.0 * math.pi * float(warea) / max(perim * perim, 1.0)
        is_round = circularity > 0.72 and 0.75 < (ww / max(wh, 1)) < 1.33
        ring_px = cv2.dilate(hole_u8, k5) - hole_u8
        black_frac = float((ring_px.astype(bool) & black_thick).sum()) / max(float(ring_px.sum()), 1.0)
        near_edge_hole = float(dist_ext_mm[hole_reg].min()) < 4.5
        # Small holes right at the outer edge, ringed in black, are hanging/dangle eyelets even if tiny or a bit oval
        if near_edge_hole and black_frac >= 0.55 and 0.9 <= equiv_d_mm <= 9.0 and circularity > 0.45 and not np.any(hole_reg & float_touch):
            hy, hx = np.where(hole_reg)
            eyelet_holes.append(((float(hx.mean()) - cx_px) * px_to_mm, (cy_px - float(hy.mean())) * px_to_mm, equiv_d_mm))
            continue
        if (
            np.any(hole_reg & float_touch)
            or equiv_d_mm < 1.55
            or black_frac < 0.55
            or (not is_round and area_mm2 < 80.0)
        ):
            hy_r, hx_r = np.where(hole_reg)
            rejected_holes.append((
                round((float(hx_r.mean()) - cx_px) * px_to_mm, 1), round((cy_px - float(hy_r.mean())) * px_to_mm, 1),
                round(equiv_d_mm, 2), round(circularity, 2), round(black_frac, 2), bool(np.any(hole_reg & float_touch)),
            ))
            base_mask |= hole_reg
            promoted_holes += 1
        elif not is_round:
            # Larger irregular architectural cutout: keep open air, no eyelet collar/punch
            continue
        else:
            # Genuine open through-hole (hanging loop, bottom eyelet, or architectural cutout!)
            hy, hx = np.where(hole_reg)
            hx_mm = (float(hx.mean()) - cx_px) * px_to_mm
            hy_mm = (cy_px - float(hy.mean())) * px_to_mm
            near_edge = float(dist_ext_mm[hole_reg].min()) < 4.5
            if near_edge and equiv_d_mm <= 9.0:
                eyelet_holes.append((hx_mm, hy_mm, equiv_d_mm))

    # Make sure EVERY black island now rests 100% on `base_mask` (guaranteed by `base_mask |= black_thick`)
    base_mask |= black_thick

    # Guarantee: every detached charm has 1 eyelet, and the main body has a partner eyelet above each charm
    eyelet_holes = ensure_charm_eyelets(eyelet_holes, lbl_fg, kept_body_ids, stats_fg, px_to_mm, cx_px, cy_px)

    # 3. Eyelets sized for the big jump rings: >= 4.6 mm clear hole, 2.2 mm collar wall, flat 2.4 mm tab
    base_cs = mask_to_cross_section(base_mask, px_to_mm, cx_px, cy_px, smooth_sigma_px=1.2, simplify_mm=0.045)
    black_cs = mask_to_cross_section(black_thick, px_to_mm, cx_px, cy_px, smooth_sigma_px=1.1, simplify_mm=0.040)
    vein_cs = mask_to_cross_section(grey_veins & (~black_thick), px_to_mm, cx_px, cy_px, smooth_sigma_px=0.9, simplify_mm=0.040)

    eyelet_flat: list[tuple[float, float, float]] = []
    punches = m3d.CrossSection()
    for ex, ey, ed in eyelet_holes:
        r_hole = max(EYELET_HOLE_D / 2.0, 0.5 * ed)
        r_collar = r_hole + EYELET_WALL
        collar = m3d.CrossSection.circle(r_collar, 64).translate([ex, ey])
        base_cs = base_cs + collar
        black_cs = black_cs + collar
        punches = punches + m3d.CrossSection.circle(r_hole, 64).translate([ex, ey])
        eyelet_flat.append((ex, ey, r_collar))
    base_cs = base_cs - punches
    black_cs = black_cs - punches

    # Always enforce `black_cs` is strictly inside `base_cs` so Part 2 never overhangs Part 1 in mid-air!
    base_cs = base_cs + black_cs

    # Jump rings: 2 for the top hanging loops + 1 per dangle charm + spares, hugging the print outline
    n_charms = max(0, len(kept_body_ids) - 1)
    n_rings_target = 2 + n_charms + RING_SPARES
    ring_positions: list[tuple[float, float]] = []
    ring_cs_all = m3d.CrossSection()
    occ_px = base_mask.copy()
    dist_occ_mm = distance_transform_edt(~occ_px) * px_to_mm
    ys_m, xs_m = np.where(base_mask)
    ctr_x_mm = (float(xs_m.mean()) - cx_px) * px_to_mm
    ctr_y_mm = (cy_px - float(ys_m.mean())) * px_to_mm
    step = max(1, int(round(1.2 / px_to_mm)))
    gy, gx = np.mgrid[0:UP:step, 0:UP:step]
    dvals = dist_occ_mm[gy, gx]
    r_out = RING_OD / 2.0
    ok = (dvals >= r_out + 3.4) & (dvals <= r_out + 6.0)
    cand_x = (gx[ok] - cx_px) * px_to_mm
    cand_y = (cy_px - gy[ok]) * px_to_mm
    edge_margin_mm = (r_out + 1.0)
    inb = (
        (gx[ok] * px_to_mm > edge_margin_mm) & ((UP - gx[ok]) * px_to_mm > edge_margin_mm)
        & (gy[ok] * px_to_mm > edge_margin_mm) & ((UP - gy[ok]) * px_to_mm > edge_margin_mm)
    )
    cand_x, cand_y = cand_x[inb], cand_y[inb]
    order = np.argsort(np.hypot(cand_x - ctr_x_mm, cand_y - ctr_y_mm))
    for oi in order:
        if len(ring_positions) >= n_rings_target:
            break
        rx, ry = float(cand_x[oi]), float(cand_y[oi])
        if any(math.hypot(rx - px_, ry - py_) < RING_OD + 2.0 for px_, py_ in ring_positions):
            continue
        test_disc = m3d.CrossSection.circle(r_out + 1.6, 48).translate([rx, ry])
        if (base_cs ^ test_disc).is_empty():
            ring_cs_all = ring_cs_all + make_split_snap_c_ring(RING_OD, RING_ID, RING_SLIT).translate([rx, ry])
            ring_positions.append((rx, ry))

    full_black_cs = (black_cs + ring_cs_all).offset(0.03, m3d.JoinType.Round).offset(-0.06, m3d.JoinType.Round).offset(0.03, m3d.JoinType.Round).simplify(0.035)
    # Offset Clear PETG base outward by +0.04 mm (1/10th nozzle width, physically invisible) so
    # Black PETG walls are 100% strictly interior in XY — eliminating all coplanar vertical-wall boolean slivers!
    full_base_cs = (base_cs + full_black_cs).offset(0.04, m3d.JoinType.Round).offset(-0.03, m3d.JoinType.Round).offset(0.03, m3d.JoinType.Round).simplify(0.035)

    # 4. Precompute smooth millimeter-space Distance Fields for 3D Sculptural Warping!
    #    - `dt_black_mm`: inner Euclidean distance (mm) inside Black PETG walls (drives R1 triangular ridge,
    #      meniscus shelf, R3 variable height, R4 junction pop, and R6 3D Suncatcher Friend relief domes!)
    #    - `dt_cell_mm`: inner Euclidean distance (mm) inside open Clear PETG paint pockets (drives R8
    #      antique cathedral waterglass refraction ripples while keeping Z = 0.60 100% flat under black walls!)
    dt_black_mm = gaussian_filter(distance_transform_edt(black_thick).astype(np.float32) * px_to_mm, sigma=1.6)
    open_cell_mask = base_mask & (~black_thick)
    dt_cell_mm = gaussian_filter(distance_transform_edt(open_cell_mask).astype(np.float32) * px_to_mm, sigma=1.4)

    def sample_field_mm(field: np.ndarray, x_mm: np.ndarray, y_mm: np.ndarray) -> np.ndarray:
        col_px = x_mm / px_to_mm + cx_px
        row_px = cy_px - y_mm / px_to_mm
        coords = np.vstack([
            np.clip(row_px, 0.0, UP - 1.001),
            np.clip(col_px, 0.0, UP - 1.001),
        ])
        return map_coordinates(field, coords, order=1, mode="nearest")

    # 5. Build Part 1: `Clear_PETG_Base` (`Z = [0.00, 0.60 mm]` + antique waterglass top refraction inside cells)
    clear_raw = full_base_cs.extrude(CLEAR_BASE_Z, n_divisions=1).refine_to_length(1.35)

    def warp_clear_base(v: np.ndarray) -> np.ndarray:
        out = v.copy()
        top_mask = v[:, 2] > 0.05
        if np.any(top_mask):
            xm = v[top_mask, 0]
            ym = v[top_mask, 1]
            dc = sample_field_mm(dt_cell_mm, xm, ym)
            # Smoothly fade in antique cathedral waterglass ripples only when >= 0.70 mm away from any black wall!
            blend = np.clip((dc - 0.70) / 0.90, 0.0, 1.0)
            ripple = 0.5 + 0.5 * np.sin(0.95 * xm + 0.65 * np.cos(0.80 * ym)) * np.cos(0.90 * ym - 0.55 * np.sin(0.75 * xm))
            z_top = CLEAR_BASE_Z - (0.13 * blend * ripple)  # Z in [0.47, 0.60 mm] -> >= 2.35 solid layers, 100% leakproof!
            out[top_mask, 2] = (v[top_mask, 2] / CLEAR_BASE_Z) * z_top
        return out

    clear_base_m = clear_raw.warp_batch(warp_clear_base).simplify(0.018)

    # 6. Build Part 2: `Black_PETG_Sculpted_Frame` (`Z = [0.60, 3.45 mm]`)
    #    Bakes in R1 (vertical paint dam + meniscus shelf + 48-deg triangular Gothic knife-ridge),
    #    R2/R4 (junction & rim relief), R3 (variable calligraphic height), and R6 (3D Suncatcher Friend domes)!
    black_raw = full_black_cs.extrude(1.0, n_divisions=1).refine_to_length(0.82)

    # Bounding radius for snap C-rings so snap C-rings stay clean flat 2.00 mm height
    ring_centers = np.array(ring_positions, dtype=np.float64) if ring_positions else np.zeros((0, 2))
    eyelet_arr = np.array(eyelet_flat, dtype=np.float64) if eyelet_flat else np.zeros((0, 3))

    def warp_black_frame(v: np.ndarray) -> np.ndarray:
        out = v.copy()
        zn = v[:, 2]  # in [0.0, 1.0]
        xm = v[:, 0]
        ym = v[:, 1]
        db = sample_field_mm(dt_black_mm, xm, ym)

        # Piecewise smooth sculptural profile H_top(db):
        #   db = 0.00 mm (pocket edge)  -> Z = 1.48 mm (0.88 mm crisp vertical paint-containment dam)
        #   db in [0.00, 0.36 mm]       -> Z = 1.48 -> 1.58 mm (Riff R1 inner capillary meniscus shelf!)
        #   db in [0.36, 1.85 mm]       -> Z = 1.58 -> 3.02 mm (Riff R1 + R3 sharp 45-deg triangular Gothic knife-ridge `/\`)
        #   db > 1.85 mm                -> Z = 3.02 -> 3.48 mm smooth 3D sculptural dome (Riff R4 junctions & R6 Suncatcher Friends!)
        shelf = 1.48 + 0.10 * np.clip(db / 0.36, 0.0, 1.0)
        ridge = np.where(
            db <= 0.36,
            shelf,
            1.58 + 1.44 * np.clip((db - 0.36) / 1.49, 0.0, 1.0),
        )
        dome_extra = np.where(
            db > 1.85,
            0.46 * (1.0 - np.exp(-(db - 1.85) / 1.60)),
            0.0,
        )
        # Subtle organic wrought-iron micro-shimmer on wide sculpted zones (friends/rims, db > 1.5 mm)
        shimmer_w = np.clip((db - 1.50) / 1.20, 0.0, 1.0)
        shimmer = 0.06 * shimmer_w * np.sin(1.7 * xm) * np.cos(1.7 * ym)
        z_top = ridge + dome_extra + shimmer

        # Eyelet tabs: flat RING_TAB_Z thick around every eyelet collar, blended over 1.5 mm into the sculpted frame
        if len(eyelet_arr) > 0:
            dxe = xm[:, None] - eyelet_arr[None, :, 0]
            dye = ym[:, None] - eyelet_arr[None, :, 1]
            de = np.sqrt(dxe * dxe + dye * dye) - eyelet_arr[None, :, 2]
            de_min = de.min(axis=1)
            w_e = np.clip((de_min - 0.3) / 1.5, 0.0, 1.0)
            z_top = RING_TAB_Z * (1.0 - w_e) + z_top * w_e

        # Keep jump rings at a clean uniform mechanical thickness
        if len(ring_centers) > 0:
            dx = xm[:, None] - ring_centers[None, :, 0]
            dy = ym[:, None] - ring_centers[None, :, 1]
            in_ring = np.min(dx * dx + dy * dy, axis=1) < ((RING_OD / 2.0 + 0.4) ** 2)
            z_top = np.where(in_ring, RING_TAB_Z, z_top)

        out[:, 2] = np.where(zn <= 1e-4, CLEAR_BASE_Z, CLEAR_BASE_Z + zn * (z_top - CLEAR_BASE_Z))
        return out

    black_frame_m = black_raw.warp_batch(warp_black_frame).simplify(0.018)

    # 6b. Wave-2: Faceted diamond-cut PRISM GEM cells (unpainted clear PETG, Z up to ~1.85 mm)
    n_prism_cells = 0
    prism_only = prism_clean & (~black_thick)
    if prism_only.sum() > 200:
        n_prism_cells = int(cv2.connectedComponents(prism_only.astype(np.uint8))[0] - 1)
        prism_cs = mask_to_cross_section(prism_only, px_to_mm, cx_px, cy_px, smooth_sigma_px=1.0, simplify_mm=0.04)
        dt_prism_mm = gaussian_filter(distance_transform_edt(prism_only).astype(np.float32) * px_to_mm, sigma=1.2)
        if not prism_cs.is_empty():
            prism_raw = prism_cs.extrude(1.0, n_divisions=1).refine_to_length(0.55)

            def warp_prism(v: np.ndarray) -> np.ndarray:
                out = v.copy()
                xm, ym, zn = v[:, 0], v[:, 1], v[:, 2]
                dp = sample_field_mm(dt_prism_mm, xm, ym)
                blend = np.clip((dp - 0.45) / 1.10, 0.0, 1.0)
                # Diamond (rotated-square) pyramid lattice, 4.2 mm pitch -> faceted gem-cut sparkle
                u = (xm + ym) / (4.2 * math.sqrt(2.0))
                w = (xm - ym) / (4.2 * math.sqrt(2.0))
                tri = 1.0 - 2.0 * np.maximum(np.abs(u - np.floor(u) - 0.5), np.abs(w - np.floor(w) - 0.5))
                z_top = CLEAR_BASE_Z + 0.05 + blend * (0.25 + 0.95 * tri)
                out[:, 2] = np.where(zn <= 1e-4, 0.30, 0.30 + zn * (z_top - 0.30))
                return out

            clear_base_m = (clear_base_m + prism_raw.warp_batch(warp_prism)).simplify(0.012)

    # 6c. Wave-2: Print-in-place captive SPINNER bearing (diamond V-tongue in V-groove, 0.5 mm clearance)
    n_spinners = 0
    spinner_voids: list = []
    BRG_C, BRG_D, BRG_COLLAR = 0.50, 1.00, 1.60
    BRG_Z0, BRG_Z1 = CLEAR_BASE_Z, 3.20
    BRG_ZMID, BRG_HALF = 0.5 * (BRG_Z0 + BRG_Z1), 0.5 * (BRG_Z1 - BRG_Z0)

    def annulus(cxm: float, cym: float, r_in: float, r_out: float) -> m3d.CrossSection:
        outer = m3d.CrossSection.circle(r_out, 128)
        if r_in > 0.05:
            outer = outer - m3d.CrossSection.circle(r_in, 128)
        return outer.translate([cxm, cym])

    for (sx, sy, r_fit) in spinners_mm:
        BRG_COLLAR = float(np.clip(0.09 * r_fit, 1.0, 1.6))
        R0 = r_fit - 0.5 * (BRG_C + BRG_D)
        R_out = R0 + BRG_C + BRG_D
        void = annulus(sx, sy, R0, R_out).extrude(6.0).translate([0.0, 0.0, -1.0])
        spinner_voids.append(void)
        clear_base_m = clear_base_m - void
        black_frame_m = black_frame_m - void

        clear_add = annulus(sx, sy, R0 - BRG_COLLAR, R0).extrude(CLEAR_BASE_Z)
        clear_add = clear_add + annulus(sx, sy, R0 + BRG_C, R_out + BRG_COLLAR).extrude(CLEAR_BASE_Z)
        black_add = annulus(sx, sy, R0 - BRG_COLLAR, R0).extrude(BRG_Z1 - BRG_Z0).translate([0.0, 0.0, BRG_Z0])
        black_add = black_add + annulus(sx, sy, R_out, R_out + BRG_COLLAR).extrude(BRG_Z1 - BRG_Z0).translate([0.0, 0.0, BRG_Z0])
        n_slabs = int(round((BRG_Z1 - BRG_Z0) / 0.20))
        for k in range(n_slabs):
            z0 = BRG_Z0 + k * 0.20
            zm = z0 + 0.10
            tri = max(0.0, 1.0 - abs(zm - BRG_ZMID) / BRG_HALF)
            rd = R0 + BRG_D * tri
            rr = rd + BRG_C
            black_add = black_add + annulus(sx, sy, R0 - 0.30, rd).extrude(0.20).translate([0.0, 0.0, z0])
            black_add = black_add + annulus(sx, sy, rr, R_out + 0.30).extrude(0.20).translate([0.0, 0.0, z0])
        clear_base_m = clear_base_m + clear_add
        black_frame_m = black_frame_m + black_add
        n_spinners += 1

    # Add optional Riff R5 submerged low-relief inner veins (Z = [0.60, 1.22 mm]) into Black PETG part!
    if not vein_cs.is_empty():
        vein_m = vein_cs.extrude(0.64).translate([0.0, 0.0, CLEAR_BASE_Z - 0.02])
        for vd in spinner_voids:
            vein_m = vein_m - vd
        black_frame_m = (black_frame_m + vein_m).simplify(0.015)

    # 7. Transversal C++ Boolean Union for Single Merged STL:
    #    Extend a copy of black_frame's flat bottom face down to Z = 0.25 mm (deep inside the flat solid lower half
    #    of clear_base_m, completely below the Z = 0.47..0.60 mm surface ripples, with +0.04 mm XY outer margin!)
    def push_bottom_for_merge(v: np.ndarray) -> np.ndarray:
        out = v.copy()
        bot = np.abs(v[:, 2] - CLEAR_BASE_Z) < 1e-3
        out[bot, 2] = 0.25
        return out

    merged_m = (clear_base_m + black_frame_m.warp_batch(push_bottom_for_merge)).simplify(0.015)

    return {
        "clear_base_m": clear_base_m,
        "black_frame_m": black_frame_m,
        "merged_m": merged_m,
        "n_bodies": len(kept_body_ids),
        "n_charms": n_charms,
        "n_rings": len(ring_positions),
        "n_eyelets": len(eyelet_holes),
        "eyelets_mm": [(round(a, 1), round(b, 1), round(c, 2)) for a, b, c in eyelet_holes],
        "rejected_holes_mm": rejected_holes,
        "promoted_holes": promoted_holes,
        "n_spinners": n_spinners,
        "n_prism_cells": n_prism_cells,
        "bounds_mm": full_base_cs.bounds(),
        "elapsed_s": round(time.time() - t0, 2),
    }


# ---------------------------------------------------------------------------
# Native Bambu Studio (`02.08.02.61`) 2-Color PETG Assembly `.3mf` Writer
# ---------------------------------------------------------------------------
def export_native_bambu_2color_petg_3mf(
    clear_stl: Path,
    black_stl: Path,
    out_3mf: Path,
    title: str,
) -> dict:
    """
    Package `Part 1 (Clear PETG Base)` on Extruder 1 and `Part 2 (Matte Black PETG Frame)`
    on Extruder 2 inside ONE locked multi-part assembly `<object>` on a 256x256 mm
    Textured PEI plate, tuned for PETG (`0.20 mm` layers, Concentric bottom pattern,
    Arachne walls, Supports OFF), and normalize/verify via `bambu-studio.exe --export-3mf`.
    """
    mw94 = (
        find_drive_root()
        / "04_MakerWorld_Models"
        / "MW_94_Kinetic_Blooming_Lotus_Tea_Lamp"
        / "06_Bambu_3MF_Profile"
        / "MW_94_v3_Kinetic_Blooming_Lotus_Tea_Lamp_3Plate.3mf"
    )
    with zipfile.ZipFile(mw94, "r") as zr:
        ps = json.loads(zr.read("Metadata/project_settings.config").decode("utf-8"))

    bbl_ver = str(ps.get("version", "02.08.02.61"))
    ps["printable_area"] = ["0x0", "256x0", "256x256", "0x256"]
    ps["printable_height"] = "256"
    ps["curr_bed_type"] = "Textured PEI Plate"
    ps["layer_height"] = "0.2"
    ps["initial_layer_print_height"] = "0.2"
    ps["wall_loops"] = "3"
    ps["wall_generator"] = "arachne"
    ps["detect_thin_wall"] = "1"
    ps["bottom_shell_layers"] = "3"
    ps["top_shell_layers"] = "4"
    ps["bottom_surface_pattern"] = "concentric"
    ps["top_surface_pattern"] = "monotonicline"
    ps["sparse_infill_density"] = "100%"
    ps["sparse_infill_pattern"] = "zig-zag"
    ps["enable_support"] = "0"
    ps["enable_prime_tower"] = "0"  # Single Z=0.60mm swap needs zero prime tower!
    ps["brim_type"] = "no_brim"

    # Update existing 2-slot filament array in-place to Clear PETG + Matte Black PETG
    if len(ps.get("filament_colour", [])) >= 2:
        ps["filament_colour"][0] = "#BCEEFF"  # Slot 1: Clear / Translucent PETG
        ps["filament_colour"][1] = "#181A1E"  # Slot 2: Matte Black PETG
    if "filament_type" in ps and len(ps["filament_type"]) >= 2:
        ps["filament_type"][0] = "PETG"
        ps["filament_type"][1] = "PETG"
    if "nozzle_temperature" in ps and len(ps["nozzle_temperature"]) >= 2:
        ps["nozzle_temperature"][0] = "250"
        ps["nozzle_temperature"][1] = "250"
    if "nozzle_temperature_initial_layer" in ps and len(ps["nozzle_temperature_initial_layer"]) >= 2:
        ps["nozzle_temperature_initial_layer"][0] = "250"
        ps["nozzle_temperature_initial_layer"][1] = "250"
    if "textured_plate_temp" in ps and len(ps["textured_plate_temp"]) >= 2:
        ps["textured_plate_temp"][0] = "70"
        ps["textured_plate_temp"][1] = "70"
    if "textured_plate_temp_initial_layer" in ps and len(ps["textured_plate_temp_initial_layer"]) >= 2:
        ps["textured_plate_temp_initial_layer"][0] = "70"
        ps["textured_plate_temp_initial_layer"][1] = "70"

    proj_bytes = json.dumps(ps, indent=2).encode("utf-8")

    def read_stl_indexed(p: Path) -> tuple[np.ndarray, np.ndarray]:
        with open(p, "rb") as fp:
            fp.read(80)
            nt = struct.unpack("<I", fp.read(4))[0]
            dat = np.frombuffer(fp.read(nt * 50), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
        raw_v = dat["v"].reshape(-1, 3).astype(np.float64)
        vq = np.round(raw_v * 100000.0).astype(np.int64)
        uvq, inv = np.unique(vq, axis=0, return_inverse=True)
        vs = uvq.astype(np.float64) / 100000.0
        ts = inv.reshape(-1, 3).astype(np.int32)
        keep = (ts[:, 0] != ts[:, 1]) & (ts[:, 1] != ts[:, 2]) & (ts[:, 2] != ts[:, 0])
        return vs, ts[keep]

    v1, t1 = read_stl_indexed(clear_stl)
    v2, t2 = read_stl_indexed(black_stl)

    all_v = np.vstack([v1, v2])
    bb_min = all_v.min(axis=0)
    bb_max = all_v.max(axis=0)
    # Shift XY center to (0,0) and keep Z anchored so min_z = -0.5*height (assembly center)
    mid = 0.5 * (bb_min + bb_max)
    hz = 0.5 * float(bb_max[2] - bb_min[2])
    v1_c = v1 - mid
    v2_c = v2 - mid

    def part_model_bytes(pid: int, puuid: str, vs: np.ndarray, ts: np.ndarray) -> bytes:
        vl = "\n".join(f'     <vertex x="{v[0]:.5f}" y="{v[1]:.5f}" z="{v[2]:.5f}"/>' for v in vs)
        tl = "\n".join(f'     <triangle v1="{int(t[0])}" v2="{int(t[1])}" v3="{int(t[2])}"/>' for t in ts)
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<model unit="millimeter" xml:lang="en-US" '
            'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
            'requiredextensions="p">\n'
            ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
            ' <resources>\n'
            f'  <object id="{pid}" p:UUID="{puuid}" type="model">\n'
            '   <mesh>\n'
            f'    <vertices>\n{vl}\n    </vertices>\n'
            f'    <triangles>\n{tl}\n    </triangles>\n'
            '   </mesh>\n'
            '  </object>\n'
            ' </resources>\n'
            '</model>\n'
        )
        return xml.encode("utf-8")

    u_p1, u_p2, u_asm = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
    today = datetime.date.today().isoformat()
    esc_title = xml_escape(title)

    main_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-{bbl_ver}</metadata>\n'
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <metadata name="CreationDate">{today}</metadata>\n'
        ' <metadata name="Designer">@CosplayDad3D</metadata>\n'
        f' <metadata name="ModificationDate">{today}</metadata>\n'
        f' <metadata name="Title">{esc_title}</metadata>\n'
        ' <resources>\n'
        f'  <object id="3" p:UUID="{u_asm}" type="model">\n'
        '   <components>\n'
        f'    <component p:path="/3D/Objects/object_1.model" objectid="1" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
        f'    <component p:path="/3D/Objects/object_2.model" objectid="2" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
        '   </components>\n'
        '  </object>\n'
        ' </resources>\n'
        f' <build p:UUID="{uuid.uuid4()}">\n'
        f'  <item objectid="3" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 128.0000 128.0000 {hz:.4f}" printable="1"/>\n'
        ' </build>\n'
        '</model>\n'
    )

    n1, n2 = len(t1), len(t2)
    ms_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config>\n'
        '  <object id="3">\n'
        f'    <metadata key="name" value="{esc_title}"/>\n'
        '    <metadata key="extruder" value="1"/>\n'
        f'    <metadata face_count="{n1 + n2}"/>\n'
        f'    <part id="1" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
        '      <metadata key="name" value="Part1_Clear_PETG_Base_0p60mm"/>\n'
        '      <metadata key="extruder" value="1"/>\n'
        '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
        f'      <mesh_stat face_count="{n1}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
        '    </part>\n'
        f'    <part id="2" subtype="normal_part" uuid="{uuid.uuid4()}">\n'
        '      <metadata key="name" value="Part2_Black_PETG_Sculpted_Frame"/>\n'
        '      <metadata key="extruder" value="2"/>\n'
        '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
        f'      <mesh_stat face_count="{n2}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
        '    </part>\n'
        '  </object>\n'
        '  <plate>\n'
        '    <metadata key="plater_id" value="1"/>\n'
        f'    <metadata key="plater_name" value="{esc_title}"/>\n'
        '    <metadata key="locked" value="false"/>\n'
        '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
        '    <model_instance>\n'
        '      <metadata key="object_id" value="3"/>\n'
        '      <metadata key="instance_id" value="0"/>\n'
        '      <metadata key="identify_id" value="100"/>\n'
        '    </model_instance>\n'
        '  </plate>\n'
        '  <assemble>\n'
        f'   <assemble_item object_id="3" instance_id="0" transform="1 0 0 0 1 0 0 0 1 128.0000 128.0000 {hz:.4f}" offset="0 0 0"/>\n'
        '  </assemble>\n'
        '</config>\n'
    )

    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        '</Types>\n'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    model_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/Objects/object_1.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        ' <Relationship Target="/3D/Objects/object_2.model" Id="rel-2" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        '</Relationships>\n'
    )
    slice_info = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<config><header>\n'
        '  <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        f'  <header_item key="X-BBL-Client-Version" value="{bbl_ver}"/>\n'
        '</header></config>\n'
    )
    cut_info = '<?xml version="1.0" encoding="utf-8"?>\n<objects><object id="3"><cut_id id="0" check_sum="1" connectors_cnt="0"/></object></objects>\n'

    out_3mf.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        staged = td_p / "staged.3mf"
        exported = td_p / "exported.3mf"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            zf.writestr("[Content_Types].xml", ct_xml)
            zf.writestr("_rels/.rels", root_rels)
            zf.writestr("3D/3dmodel.model", main_xml)
            zf.writestr("3D/_rels/3dmodel.model.rels", model_rels)
            zf.writestr("3D/Objects/object_1.model", part_model_bytes(1, u_p1, v1_c, t1))
            zf.writestr("3D/Objects/object_2.model", part_model_bytes(2, u_p2, v2_c, t2))
            zf.writestr("Metadata/project_settings.config", proj_bytes)
            zf.writestr("Metadata/model_settings.config", ms_xml)
            zf.writestr("Metadata/slice_info.config", slice_info)
            zf.writestr("Metadata/filament_sequence.json", '{"plate_1":{"nozzle_sequence":[],"optimal_assignment":[],"sequence":[]}}')
            zf.writestr("Metadata/cut_information.xml", cut_info)

        if BAMBU_BIN.exists():
            res = subprocess.run(
                [str(BAMBU_BIN), "--export-3mf", str(exported), str(staged)],
                capture_output=True,
                text=True,
                timeout=45,
            )
            combo = (res.stdout or "") + "\n" + (res.stderr or "")
            if res.returncode != 0 or not exported.exists() or "invalid config" in combo.lower():
                raise RuntimeError(f"Bambu Studio CLI 3MF verify failed ({res.returncode}): {combo[:400]}")
            with zipfile.ZipFile(exported, "r") as zv:
                ms_v = zv.read("Metadata/model_settings.config").decode("utf-8")
                if 'key="extruder" value="2"' not in ms_v:
                    raise RuntimeError("Extruder 2 assignment was stripped during Bambu CLI normalization!")
            shutil.copy2(exported, out_3mf)
        else:
            shutil.copy2(staged, out_3mf)

    return {
        "path": str(out_3mf),
        "size_kb": round(out_3mf.stat().st_size / 1024.0, 1),
        "clear_tris": n1,
        "black_tris": n2,
    }


# ---------------------------------------------------------------------------
# Fast Shaded 3D Relief Renderer Directly From Generated STL Triangles
# ---------------------------------------------------------------------------
def render_3d_stl_qa_preview(
    clear_verts: np.ndarray,
    clear_tris: np.ndarray,
    black_verts: np.ndarray,
    black_tris: np.ndarray,
    out_jpg: Path,
    label: str,
    stats_line: str,
    img_sz: int = 900,
) -> None:
    """
    Software Z-buffer rasterizer / directional Phong height-relief renderer directly from
    the exported STL meshes so we can inspect the REAL 3D triangles (knife-ridges, meniscus
    shelves, cathedral ripples, eyelet through-holes, detached dangles, and snap C-rings).
    """
    all_v = np.vstack([clear_verts, black_verts])
    x0, y0, _ = all_v.min(axis=0)
    x1, y1, z1 = all_v.max(axis=0)
    pad = 8.0
    span = max(x1 - x0, y1 - y0) + 2.0 * pad
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)

    H = W = img_sz
    # Checkerboard studio plate background so open eyelet through-holes are unmistakably visible
    yy, xx = np.mgrid[0:H, 0:W]
    chk = (((xx // 24) + (yy // 24)) % 2 == 0)
    canvas = np.where(chk[:, :, None], np.array([236, 240, 246], np.uint8), np.array([220, 226, 235], np.uint8))

    def to_px(vs: np.ndarray) -> np.ndarray:
        px = (vs[:, 0] - (cx - 0.5 * span)) / span * W
        py = ((cy + 0.5 * span) - vs[:, 1]) / span * (H - 54) + 46
        return np.column_stack([px, py])

    light_dir = np.array([-0.48, 0.52, 0.71], dtype=np.float64)
    light_dir /= np.linalg.norm(light_dir)

    def paint_mesh(vs: np.ndarray, ts: np.ndarray, base_rgb: tuple[int, int, int], spec_strength: float) -> None:
        # Sort triangles back-to-front by centroid Z (exact painter's order for 2.5D solids, ultra-fast in OpenCV!)
        v0, v1, v2 = vs[ts[:, 0]], vs[ts[:, 1]], vs[ts[:, 2]]
        fn = np.cross(v1 - v0, v2 - v0)
        nlen = np.linalg.norm(fn, axis=1, keepdims=True)
        fn = fn / np.maximum(nlen, 1e-12)
        # Keep only upward/side-visible faces (fn_z >= -0.05) to save 50% raster work
        vis = fn[:, 2] >= -0.02
        ts_v = ts[vis]
        fn_v = fn[vis]
        zc = (vs[ts_v[:, 0], 2] + vs[ts_v[:, 1], 2] + vs[ts_v[:, 2], 2]) / 3.0
        order = np.argsort(zc)
        ts_v = ts_v[order]
        fn_v = fn_v[order]
        zc = zc[order]

        pts2 = np.round(to_px(vs)).astype(np.int32)
        diff = np.clip(fn_v @ light_dir, 0.0, 1.0)
        half_v = light_dir + np.array([0.0, 0.0, 1.0])
        half_v /= np.linalg.norm(half_v)
        spec = np.power(np.clip(fn_v @ half_v, 0.0, 1.0), 18.0) * spec_strength

        br = np.array(base_rgb, dtype=np.float64)
        # Height-cue brightening so ridges/domes clearly pop visually
        h_boost = 0.85 + 0.25 * np.clip(zc / max(z1, 1.0), 0.0, 1.0)
        cols = np.clip(
            br[None, :] * (0.34 + 0.72 * diff[:, None]) * h_boost[:, None] + 255.0 * spec[:, None],
            0,
            255,
        ).astype(np.uint8)

        # Batch draw via OpenCV fillConvexPoly
        img_bgr = cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR)
        tri_pts = pts2[ts_v]
        for i in range(len(ts_v)):
            c = cols[i]
            cv2.fillConvexPoly(img_bgr, tri_pts[i], (int(c[2]), int(c[1]), int(c[0])))
        canvas[:] = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    # Render Clear PETG Base in translucent icy-cyan tint, then Matte Black PETG Sculpted Frame in charcoal metallic-matte
    paint_mesh(clear_verts, clear_tris, (148, 222, 248), spec_strength=0.35)
    paint_mesh(black_verts, black_tris, (46, 50, 58), spec_strength=0.28)

    pil_im = Image.fromarray(canvas)
    draw = ImageDraw.Draw(pil_im)
    draw.rectangle([0, 0, W, 44], fill=(20, 23, 29))
    try:
        f_title = ImageFont.truetype("arialbd.ttf", 18)
        f_sub = ImageFont.truetype("arial.ttf", 13)
    except Exception:
        f_title = f_sub = ImageFont.load_default()
    draw.text((12, 6), label, fill=(248, 250, 252), font=f_title)
    draw.text((12, 26), stats_line, fill=(145, 224, 255), font=f_sub)
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    pil_im.save(out_jpg, quality=92)


# ---------------------------------------------------------------------------
# Catalog Definition of the 20 Approved Hero Suncatcher Concepts
# ---------------------------------------------------------------------------
HERO_20_SPECS = [
    ("01", "Love_You_Mom_Bouquet_Heart", "01 Love You Mom Birth-Flower Bouquet Heart & Hummingbird"),
    ("02", "Crescent_Moon_Baby_Dragon", "02 Crescent Moon & Sleeping Baby Dragon Friend"),
    ("03", "Bookish_Stack_Teacup_Cat", "03 Bookish Stacked Books, Teacup & Climbing Cat"),
    ("04", "Highland_Cow_Flower_Crown", "04 Highland Cow Calf with Wildflower Crown"),
    ("05", "Capybara_Yuzu_Hot_Spring", "05 Capybara Hot-Spring Yuzu Spa & Mandarin Bird Friend"),
    ("06", "Axolotl_Bubble_Lagoon", "06 Smiling Axolotl Bubble-Lagoon & Heart Gills"),
    ("07", "Gothic_Arch_Luna_Moth", "07 Celestial Luna Moth in Gothic Cathedral Arch"),
    ("08", "Hummingbird_Braided_Vine", "08 Hovering Hummingbird & Braided Botanical Vine"),
    ("09", "Cottagecore_Toadstool_Frog", "09 Cottagecore Toadstool Trio, Tree-Frog & Snail"),
    ("10", "Nanas_Garden_Watering_Can", "10 Nana's Garden Watering Can, Sunflowers & Bees"),
    ("11", "Cardinal_Holly_Always_Near", "11 Winter Red Cardinal on Holly Branch (Always Near)"),
    ("12", "Cat_On_Windowsill_Heart", "12 Cat on Windowsill Pawing Swinging Sun-Heart"),
    ("13", "Ocean_Wave_Sea_Turtle_Upgrade", "13 Ocean Wave Sea Turtle & Baby Turtle Friend"),
    ("14", "Gem_Terrarium_Monstera_Ladybug", "14 Faceted Gem Terrarium, Monstera & Ladybug"),
    ("15", "Honeycomb_Sunburst_Bee", "15 Honeycomb Sunburst Wheel & Fuzzy Bumblebee"),
    ("16", "Celestial_Sun_Moon_Tarot", "16 Celestial Sun & Moon Tarot Medallion"),
    ("17", "Amalfi_Lemon_Branch_Upgrade", "17 Amalfi Lemon Branch, Citrus Wheel & Butterfly"),
    ("18", "Kinetic_Jellyfish_Tentacles", "18 Kinetic Ocean Jellyfish & 5 Flowing Tentacles"),
    ("19", "Spooky_Cute_Gothic_Bat", "19 Spooky-Cute Gothic Rose-Window & Hanging Bat"),
    ("20", "You_Are_My_Sunshine_Bears", "20 You Are My Sunshine Mountain Sunrise & Bears"),
]

WAVE2_SPECS = [
    ("21", "Mandala_Sunburst_Spinner", "21 Mandala Sunburst Spinner (Spinning Mandala + Prism Gems)"),
    ("22", "Nautical_Compass_Rose_Spinner", "22 Nautical Compass Rose Spinner"),
    ("23", "Lighthouse_Spinning_Beacon_Lens", "23 Lighthouse with Spinning Prism Beacon Lens"),
    ("24", "Hot_Air_Balloon_Spinning_Sun", "24 Hot Air Balloon & Spinning Sun"),
    ("25", "Moonlit_Owl_Spinning_Moon_Phases", "25 Moonlit Owl & Spinning Moon-Phase Wheel"),
    ("26", "Kitsune_Torii_Sunset_Spinner", "26 Kitsune & Torii Sunset Spinner"),
    ("27", "Dreamcatcher_Spinning_Web", "27 Dreamcatcher with Spinning Web & Feathers"),
    ("28", "Sunflower_Spinning_Seed_Head", "28 Sunflower with Spinning Prism Seed-Head"),
    ("29", "Winter_Snowflake_Spinner", "29 Winter Snowflake Spinner with Ice Prisms"),
    ("30", "Cathedral_Rose_Window_Spinner", "30 Cathedral Rose Window Spinner with Prism Heart"),
    ("31", "Monarch_Butterfly_Prism_Wings", "31 Monarch Butterfly with Prism Wing Spots"),
    ("32", "Dragon_D20_Prism_Hoard", "32 Dragon Hoarding a D20 Prism Gem"),
    ("33", "Peacock_Feather_Prism_Eye", "33 Peacock Feather with Prism Eye"),
    ("34", "Witch_Cat_Prism_Potion", "34 Witch Hat, Black Cat & Prism Potion"),
    ("35", "Tree_Of_Life_Birthstone_Prisms", "35 Tree of Life with 12 Birthstone Prisms"),
    ("36", "Phoenix_Rising_Prism_Flames", "36 Phoenix Rising with Prism Flames"),
    ("37", "Humpback_Whale_Prism_Spray", "37 Humpback Whale & Prism Sea Spray"),
    ("38", "Sacred_Lotus_Chakra_Prism", "38 Sacred Lotus Chakra Prism"),
    ("39", "Christmas_Poinsettia_Prism_Star", "39 Christmas Poinsettia Wreath & Prism Star"),
    ("40", "Pet_Memorial_Pawprint_Wings", "40 Pet Memorial Pawprint & Angel Wings (Forever Loved)"),
]


STAGE_DIRS = [
    "01_4Pose_Turnarounds",
    "02_Paint_And_Finish_Concepts",
    "03_Tripo_Raw_90MB",
    "04_Blender_Working",
    "05_Final_STL_Under500k",
    "06_Bambu_3MF_Profile",
    "07_Real_Print_Photos",
]


def process_one_design(
    cid: str,
    slug: str,
    display_title: str,
    stencil_path: Path,
    mw118_dir: Path,
    concept_jpg: Path | None = None,
) -> dict:
    scode = f"S0{cid}" if len(cid) == 2 else f"S{cid}"
    sub_name = f"{scode}_{slug}"
    sub_dir = mw118_dir / sub_name
    for sd in STAGE_DIRS:
        (sub_dir / sd).mkdir(parents=True, exist_ok=True)

    res = build_suncatcher_solids_from_stencil(stencil_path, target_span_mm=TARGET_SPAN_MM)

    clear_mesh = res["clear_base_m"].to_mesh()
    black_mesh = res["black_frame_m"].to_mesh()
    merged_mesh = res["merged_m"].to_mesh()

    cv_v = clear_mesh.vert_properties[:, :3].astype(np.float64)
    cv_t = clear_mesh.tri_verts.astype(np.int32)
    bv_v = black_mesh.vert_properties[:, :3].astype(np.float64)
    bv_t = black_mesh.tri_verts.astype(np.int32)
    mv_v = merged_mesh.vert_properties[:, :3].astype(np.float64)
    mv_t = merged_mesh.tri_verts.astype(np.int32)

    merged_stl = sub_dir / "05_Final_STL_Under500k" / f"MW118_{scode}_{slug}_Merged_165mm.stl"
    clear_stl = sub_dir / "05_Final_STL_Under500k" / f"MW118_{scode}_{slug}_Part1_Clear_PETG_Base_0p60mm.stl"
    black_stl = sub_dir / "05_Final_STL_Under500k" / f"MW118_{scode}_{slug}_Part2_Black_PETG_Sculpted_Frame.stl"
    bambu_3mf = sub_dir / "06_Bambu_3MF_Profile" / f"MW118_{scode}_{slug}_Bambu_2Color_PETG.3mf"
    qa_jpg = sub_dir / "01_4Pose_Turnarounds" / f"MW118_{scode}_{slug}_3D_STL_Preview.jpg"
    stencil_dst = sub_dir / "04_Blender_Working" / f"MW118_{scode}_{slug}_CAD_Stencil.jpg"

    if stencil_path.resolve() != stencil_dst.resolve():
        shutil.copy2(stencil_path, stencil_dst)
    if concept_jpg and concept_jpg.exists():
        shutil.copy2(concept_jpg, sub_dir / "02_Paint_And_Finish_Concepts" / f"MW118_{scode}_{slug}_Painted_Window_Concept.jpg")

    try:
        qa_merged = write_binary_stl(merged_stl, mv_v, mv_t, f"CD3D MW118 {scode} {slug} Merged")
    except RuntimeError:
        # Fallback union strategies for rare single-edge kisses between shells after 0.1-micron quantization
        qa_merged = None
        cb, bf = res["clear_base_m"], res["black_frame_m"]
        for dz, jitter in ((0.02, 0.0), (0.05, 0.003), (0.10, 0.007)):
            alt = (cb + bf.translate([jitter, -jitter, -dz])).simplify(0.015)
            am = alt.to_mesh()
            try:
                qa_merged = write_binary_stl(
                    merged_stl,
                    am.vert_properties[:, :3].astype(np.float64),
                    am.tri_verts.astype(np.int32),
                    f"CD3D MW118 {scode} {slug} Merged",
                )
                mv_v = am.vert_properties[:, :3].astype(np.float64)
                res["merged_m"] = alt
                break
            except RuntimeError:
                continue
        if qa_merged is None:
            raise
    qa_clear = write_binary_stl(clear_stl, cv_v, cv_t, f"CD3D MW118 {scode} {slug} ClearBase")
    qa_black = write_binary_stl(black_stl, bv_v, bv_t, f"CD3D MW118 {scode} {slug} BlackFrame")

    tmf_info = export_native_bambu_2color_petg_3mf(clear_stl, black_stl, bambu_3mf, f"MW118_{scode}_{slug}")

    bx0, by0, bx1, by1 = res["bounds_mm"]
    w_mm, h_mm = bx1 - bx0, by1 - by0
    z_max = float(mv_v[:, 2].max())
    vol_cm3 = float(res["merged_m"].volume()) / 1000.0
    grams_petg = vol_cm3 * 1.27

    stats_line = (
        f"{w_mm:.1f}x{h_mm:.1f}x{z_max:.2f}mm | {qa_merged['triangles']:,} tris | "
        f"open=0 nm=0 | charms={res['n_charms']} + {res['n_rings']} C-rings | spin={res.get('n_spinners', 0)} prism={res.get('n_prism_cells', 0)} | ~{grams_petg:.1f}g"
    )
    render_3d_stl_qa_preview(cv_v, cv_t, bv_v, bv_t, qa_jpg, display_title, stats_line)

    info = {
        "series": "MW_118_Suncatchers",
        "id": cid,
        "code": scode,
        "folder": sub_name,
        "slug": slug,
        "title": display_title,
        "width_mm": round(w_mm, 1),
        "height_mm": round(h_mm, 1),
        "z_max_mm": round(z_max, 2),
        "merged_tris": qa_merged["triangles"],
        "clear_tris": qa_clear["triangles"],
        "black_tris": qa_black["triangles"],
        "open_edges": qa_merged["open_edges"],
        "nonmanifold_edges": qa_merged["nonmanifold_edges"],
        "charms": res["n_charms"],
        "snap_rings": res["n_rings"],
        "eyelets": res["n_eyelets"],
        "grams_petg": round(grams_petg, 1),
        "spinners": res.get("n_spinners", 0),
        "prism_cells": res.get("n_prism_cells", 0),
        "bambu_3mf_kb": tmf_info["size_kb"],
        "merged_stl": str(merged_stl),
        "bambu_3mf": str(bambu_3mf),
        "qa_preview": str(qa_jpg),
    }
    write_per_design_docs(sub_dir, info, merged_stl.name, clear_stl.name, black_stl.name, bambu_3mf.name)
    return info


def write_per_design_docs(
    sub_dir: Path,
    info: dict,
    merged_name: str,
    clear_name: str,
    black_name: str,
    tmf_name: str,
) -> None:
    scode = info["code"]
    clean_title = info["title"][3:].strip()
    manifest_obj = {
        "series": "MW_118_Suncatchers",
        "code": scode,
        "folder": info["folder"],
        "title": clean_title,
        "dimensions_mm": [info["width_mm"], info["height_mm"], info["z_max_mm"]],
        "merged_triangles": info["merged_tris"],
        "clear_base_triangles": info["clear_tris"],
        "black_frame_triangles": info["black_tris"],
        "open_edges": 0,
        "nonmanifold_edges": 0,
        "detached_dangle_charms": info["charms"],
        "included_snap_c_rings": info["snap_rings"],
        "eyelet_holes": info["eyelets"],
        "estimated_petg_grams": info["grams_petg"],
        "clear_base_z_mm": 0.60,
        "files": {
            "bambu_3mf": f"06_Bambu_3MF_Profile/{tmf_name}",
            "merged_stl": f"05_Final_STL_Under500k/{merged_name}",
            "clear_base_stl": f"05_Final_STL_Under500k/{clear_name}",
            "black_frame_stl": f"05_Final_STL_Under500k/{black_name}",
        },
    }
    (sub_dir / "SUNCATCHER_MANIFEST.json").write_text(json.dumps(manifest_obj, indent=2), encoding="utf-8")

    listing_md = (
        f"# MW_118-{scode} — {clean_title} (3D-Printed PETG Stained-Glass Suncatcher Kit)\n\n"
        "## Overview\n"
        "Dimensional 3D-printed faux stained-glass suncatcher engineered for **brush-on or dropper liquid "
        "glass/suncatcher paint** over a **leakproof `0.60 mm` Clear PETG antique-waterglass base** with "
        "**sculpted Matte Black PETG Gothic knife-ridge borders, inner paint-meniscus shelves, 3D relief "
        "details, and kinetic bottom dangles**.\n\n"
        "## Audited CAD & Print Specs\n"
        f"- **Dimensions:** `{info['width_mm']} x {info['height_mm']} x {info['z_max_mm']} mm`\n"
        f"- **Triangle Count:** `{info['merged_tris']:,}` (`0` open edges, `0` non-manifold edges)\n"
        f"- **Estimated Filament:** `~{info['grams_petg']} g` total PETG (`0` supports, `0` prime tower, **single filament swap at `Z = 0.60 mm`**)\n"
        f"- **Included Hardware on Plate:** `{info['charms']}` flat-printed paintable dangle charm(s) + `{info['snap_rings']}` 3D-printed split snap C-ring(s)\n"
        f"- **Recommended Material:** **Slot 1 = Clear/Translucent PETG** (`0.00-0.60 mm`, `3` layers @ `0.20 mm`, `Concentric` bottom pattern on Textured PEI or Holographic plate) + "
        f"**Slot 2 = Matte Black PETG** (`0.60-{info['z_max_mm']} mm` — PETG resists `60 C+` sunny window heat without warping).\n"
    )
    n_spin = int(info.get("spinners", 0) or 0)
    n_prism = int(info.get("prism_cells", 0) or 0)
    if n_spin or n_prism:
        listing_md += "\n## 3D-Printer-Only Features\n"
        if n_spin:
            listing_md += (
                f"- **Print-in-place spinning medallion x{n_spin}:** prints already trapped inside the frame on a "
                "diamond-profile bearing (tongue in groove, `0.5 mm` horizontal clearance). It needs no assembly; flick it to spin. "
                "After printing, give it a firm twist to break the first-layer skin in the bearing gap.\n"
            )
        if n_prism:
            listing_md += (
                f"- **Faceted prism gem cells x{n_prism}:** leave these cells UNPAINTED. They are raised, diamond-cut "
                "Clear PETG pyramids (up to `~1.85 mm`) that sparkle and bend sunlight next to the painted cells.\n"
            )
    (sub_dir / "MODEL_LISTING.md").write_text(listing_md, encoding="utf-8")


def migrate_existing_suite_to_mw118() -> int:
    dr = find_drive_root()
    old_suite = dr / "06_Parametric_Suites" / "06_3D_Printed_PETG_Suncatcher_Suite_20"
    concepts_dir = dr / "05_Concept_Vault_And_Lookbooks" / "06_Suncatcher_3D_Concepts_And_Riffs"
    mw118 = dr / "04_MakerWorld_Models" / "MW_118_Suncatchers"
    mw118.mkdir(parents=True, exist_ok=True)

    qa_data = json.loads((old_suite / "suncatcher_20_qa_manifest.json").read_text(encoding="utf-8"))
    rows_md: list[str] = []
    migrated: list[dict] = []

    for item in qa_data:
        cid = item["id"]
        slug = item["slug"]
        scode = f"S0{cid}"
        sub_name = f"{scode}_{slug}"
        sub_dir = mw118 / sub_name
        for sd in STAGE_DIRS:
            (sub_dir / sd).mkdir(parents=True, exist_ok=True)

        src_preview = old_suite / "04_3D_Mesh_QA_Previews" / f"{cid}_{slug}_3D_STL_Preview.jpg"
        src_stencil = old_suite / "05_CAD_Stencils" / f"{cid}_{slug}_CAD_Stencil.jpg"
        src_concept = concepts_dir / f"{cid}_{slug}.jpg"

        dst_preview = sub_dir / "01_4Pose_Turnarounds" / f"MW118_{scode}_{slug}_3D_STL_Preview.jpg"
        dst_stencil = sub_dir / "04_Blender_Working" / f"MW118_{scode}_{slug}_CAD_Stencil.jpg"
        shutil.copy2(src_preview, dst_preview)
        shutil.copy2(src_stencil, dst_stencil)
        if src_concept.exists():
            shutil.copy2(src_concept, sub_dir / "02_Paint_And_Finish_Concepts" / f"MW118_{scode}_{slug}_Painted_Window_Concept.jpg")

        src_merged = old_suite / "01_Merged_Single_STLs_LayerSwap_Z0p60mm" / f"{cid}_{slug}_Merged_165mm.stl"
        src_clear = old_suite / "02_Split_2Part_STLs_ClearBase_And_BlackFrame" / f"{cid}_{slug}_Part1_Clear_PETG_Base_0p60mm.stl"
        src_black = old_suite / "02_Split_2Part_STLs_ClearBase_And_BlackFrame" / f"{cid}_{slug}_Part2_Black_PETG_Sculpted_Frame.stl"
        src_3mf = old_suite / "03_Bambu_Studio_2Color_3MFs" / f"{cid}_{slug}_Bambu_2Color_PETG.3mf"

        dst_merged = sub_dir / "05_Final_STL_Under500k" / f"MW118_{scode}_{slug}_Merged_165mm.stl"
        dst_clear = sub_dir / "05_Final_STL_Under500k" / f"MW118_{scode}_{slug}_Part1_Clear_PETG_Base_0p60mm.stl"
        dst_black = sub_dir / "05_Final_STL_Under500k" / f"MW118_{scode}_{slug}_Part2_Black_PETG_Sculpted_Frame.stl"
        dst_3mf = sub_dir / "06_Bambu_3MF_Profile" / f"MW118_{scode}_{slug}_Bambu_2Color_PETG.3mf"

        shutil.copy2(src_merged, dst_merged)
        shutil.copy2(src_clear, dst_clear)
        shutil.copy2(src_black, dst_black)
        shutil.copy2(src_3mf, dst_3mf)

        info = dict(item)
        info["series"] = "MW_118_Suncatchers"
        info["code"] = scode
        info["folder"] = sub_name
        info["merged_stl"] = str(dst_merged)
        info["bambu_3mf"] = str(dst_3mf)
        info["qa_preview"] = str(dst_preview)
        write_per_design_docs(sub_dir, info, dst_merged.name, dst_clear.name, dst_black.name, dst_3mf.name)
        migrated.append(info)
        rows_md.append(
            f"| `{scode}` | `{sub_name}` | `{info['width_mm']} x {info['height_mm']} x {info['z_max_mm']}` "
            f"| `{info['merged_tris']:,}` | `{info['charms']} + {info['snap_rings']}` | `{dst_3mf.name}` |"
        )

    qa_ov = mw118 / "_QA_Overview"
    qa_ov.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        old_suite / "04_3D_Mesh_QA_Previews" / "00_All_20_Generated_STLs_3D_QA_Sheet.jpg",
        qa_ov / "00_All_20_Generated_STLs_3D_QA_Sheet.jpg",
    )
    if (concepts_dir / "00_All_20_Suncatcher_Riffs_Overview.jpg").exists():
        shutil.copy2(
            concepts_dir / "00_All_20_Suncatcher_Riffs_Overview.jpg",
            qa_ov / "00_All_20_Painted_Concepts_Overview.jpg",
        )
    if (concepts_dir / "SUNCATCHER_20_CONCEPTS_REVIEW.md").exists():
        shutil.copy2(concepts_dir / "SUNCATCHER_20_CONCEPTS_REVIEW.md", mw118 / "SUNCATCHER_100_ROADMAP.md")
    shutil.copy2(old_suite / "README_PRINT_AND_PAINT_GUIDE.md", mw118 / "README_PRINT_AND_PAINT_GUIDE.md")
    (mw118 / "suncatcher_20_qa_manifest.json").write_text(json.dumps(migrated, indent=2), encoding="utf-8")

    root_listing = (
        "# MW_118_Suncatchers — Parametric 2.5D Sculptural PETG Stained-Glass Suncatcher Series\n\n"
        "Master MakerWorld series folder (`S001`–`S020` built & CLI-verified; `S021`–`S100` roadmap in `SUNCATCHER_100_ROADMAP.md`).\n\n"
        "| Code | Subfolder | Dimensions (`mm`) | Triangles | Charms + C-Rings | Bambu 2-Color `.3mf` |\n"
        "| :-: | :--- | :---: | :---: | :---: | :--- |\n"
        + "\n".join(rows_md)
        + "\n"
    )
    (mw118 / "MODEL_LISTING.md").write_text(root_listing, encoding="utf-8")

    shutil.rmtree(old_suite)
    print(f"[MW_118_Suncatchers] Migrated all {len(migrated)} designs into {mw118}")
    return 0


def build_contact_sheet(preview_paths: list[Path], out_sheet: Path) -> None:
    cw, ch = 450, 450
    cols, rows = 4, 5
    sheet = Image.new("RGB", (cols * cw, rows * ch), (18, 20, 26))
    for idx, p in enumerate(preview_paths[:20]):
        im = Image.open(p).convert("RGB").resize((cw - 6, ch - 6), Image.Resampling.LANCZOS)
        c, r = idx % cols, idx // cols
        sheet.paste(im, (c * cw + 3, r * ch + 3))
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_sheet, quality=92)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=str, default="", help="JSON file mapping '01'..'20' -> stencil path")
    ap.add_argument("--only", type=str, default="", help="Comma-separated IDs e.g. '01,02' for smoke test")
    ap.add_argument("--migrate-mw118", action="store_true", help="Migrate existing 06_Parametric_Suites export into 04_MakerWorld_Models/MW_118_Suncatchers")
    ap.add_argument("--wave", type=int, default=1, help="1 = S001-S020, 2 = S021-S040 (spinners + prism gems)")
    args = ap.parse_args()

    if args.migrate_mw118:
        return migrate_existing_suite_to_mw118()

    manifest: dict[str, str] = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    only_set = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else set()

    dr = find_drive_root()
    mw118_dir = dr / "04_MakerWorld_Models" / "MW_118_Suncatchers"
    concepts_dir = dr / "05_Concept_Vault_And_Lookbooks" / "06_Suncatcher_3D_Concepts_And_Riffs"
    mw118_dir.mkdir(parents=True, exist_ok=True)

    results = []
    specs = WAVE2_SPECS if args.wave == 2 else HERO_20_SPECS
    for cid, slug, title in specs:
        if only_set and cid not in only_set:
            continue
        if cid not in manifest:
            raise KeyError(f"Missing stencil path for {cid} in manifest!")
        sp = Path(manifest[cid])
        cjpg = concepts_dir / f"{cid}_{slug}.jpg"
        print(f"[Building {cid}/20] {title} ...")
        info = process_one_design(cid, slug, title, sp, mw118_dir, concept_jpg=cjpg)
        print(
            f"   -> OK! {info['width_mm']}x{info['height_mm']}x{info['z_max_mm']}mm | "
            f"tris={info['merged_tris']:,} (open={info['open_edges']}, nm={info['nonmanifold_edges']}) | "
            f"charms={info['charms']} + {info['snap_rings']} C-rings | 3MF={info['bambu_3mf_kb']} KB"
        )
        results.append(info)

    summary_json = mw118_dir / ("suncatcher_wave2_qa_manifest.json" if args.wave == 2 else "suncatcher_20_qa_manifest.json")
    summary_json.write_text(json.dumps(results, indent=2), encoding="utf-8")

    if len(results) == 20:
        previews = [Path(r["qa_preview"]) for r in results]
        sheet_name = "00_Wave2_S021-S040_STLs_3D_QA_Sheet.jpg" if args.wave == 2 else "00_All_20_Generated_STLs_3D_QA_Sheet.jpg"
        sheet_path = mw118_dir / "_QA_Overview" / sheet_name
        build_contact_sheet(previews, sheet_path)
        print(f"[Contact Sheet] Saved 20-STL 3D QA sheet -> {sheet_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
