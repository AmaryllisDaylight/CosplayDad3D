#!/usr/bin/env python3
"""
Promoted Precision 4x6" Sculpted Picture Frame Chassis & Hardware SDK
(`cosplaydad.cad.parts.photo_frame`)
=====================================================================
Provides the bulletproof, 100% support-free mechanical foundation for sculpted
picture frames across all AutoLab engines (V8 Relief Fusion, V9 RTX 3090 3D,
and Hybrid Fusion):

  - Outer frame footprint : 195.0 x 244.0 mm (fits 256 x 256 mm Bambu A1/P1/X1 beds)
  - Photo capacity        : Standard 4x6" (101.6 x 152.4 mm) + optional 1.0 mm clear cover
  - Inner sight opening   : 95.0 x 145.0 mm (3.3 mm overlap per edge so photo stays locked)
  - 100% Support-Free Rear Rabbet:
      * Flat rear face at Y = +5.5 mm (`0.00000 mm` flat when oriented face-up on PEI `Z=0`)
      * Vertical rabbet wall: 103.6 x 154.4 mm, depth 4.8 mm
      * 45.0 deg self-supporting inward bevel tapering 103.6x154.4 -> 95.0x145.0 mm
      * Zero flat ceilings -> zero supports -> zero overhang sag
  - Solid-Border Keyhole Wall Mounts (Portrait top + Landscape right) with 45 deg roofs
  - Plate 2 Hardware Kit (`build_hardware_kit`):
      1. Rigid Backplate with recessed Primary Armorer's Shield (`COSPLAY / DAD 3D`, 26 mm)
      2. Left & Right Sliding Deadbolt Lock Bars (0.20 mm/side Goldilocks clearances)
      3. Slide-In 16 deg Easel Kickstand (prints dead-flat on its side, zero supports)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import manifold3d as mf
import numpy as np
from PIL import Image

from cosplaydad.cad.parts.print_assembly import apply_foundry_mark_to_flat_face
from cosplaydad.cad.stl_io import audit_prop_stl, export_binary_stl_from_manifold


@dataclass(frozen=True)
class FrameSpec:
    outer_w: float = 195.0
    outer_h: float = 244.0
    sight_w: float = 95.0
    sight_h: float = 145.0
    rabbet_w: float = 103.6
    rabbet_h: float = 154.4
    base_thick: float = 11.0  # Y: -5.5 (front deck) .. +5.5 (flat back)
    rabbet_straight_depth: float = 4.8
    bevel_depth: float = 4.3  # 45 deg bevel from rabbet (103.6x154.4) to sight (95.0x145.0)
    outer_rim_w: float = 3.8
    outer_rim_h: float = 4.2
    inner_rim_w: float = 4.4
    inner_rim_h: float = 3.6
    lock_z_offsets: Tuple[float, float] = (-42.0, +42.0)
    lock_pocket_h_z: float = 14.0
    lock_pocket_depth_x: float = 4.2
    lock_pocket_y_start: float = 1.0
    lock_pocket_y_thick: float = 2.8

    @property
    def y_back(self) -> float:
        return +0.5 * self.base_thick

    @property
    def y_front(self) -> float:
        return -0.5 * self.base_thick

    @property
    def z_mid(self) -> float:
        return 0.5 * self.outer_h


DEFAULT_FRAME_SPEC = FrameSpec()


def _rect_poly(w: float, h: float, cx: float = 0.0, cy: float = 0.0) -> List[Tuple[float, float]]:
    hw, hh = 0.5 * w, 0.5 * h
    return [
        (cx - hw, cy - hh),
        (cx + hw, cy - hh),
        (cx + hw, cy + hh),
        (cx - hw, cy + hh),
    ]


def _loft_rect_y(w0: float, h0: float, y0: float, w1: float, h1: float, y1: float, z_mid: float) -> mf.Manifold:
    """Create a watertight frustum/prism along Y between two centered X-Z rectangles."""
    if y1 < y0:
        return _loft_rect_y(w1, h1, y1, w0, h0, y0, z_mid)
    eps = 0.02
    span = max(eps * 2.0, abs(y1 - y0))
    s0 = mf.Manifold.extrude(mf.CrossSection([_rect_poly(w0, h0)]), eps)
    s1 = mf.Manifold.extrude(mf.CrossSection([_rect_poly(w1, h1)]), eps).translate([0.0, 0.0, span - eps])
    hull_z = mf.Manifold.hull(s0 + s1)
    # det([[1,0,0],[0,0,1],[0,-1,0]]) = +1 (exact proper rotation mapping local Z -> +Y, local -Y -> +Z)
    mat = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, y0],
            [0.0, -1.0, 0.0, z_mid],
        ],
        dtype=np.float64,
    )
    return hull_z.transform(mat)


def _box_xyz(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> mf.Manifold:
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], center=False).translate([x0, y0, z0])


def _make_support_free_keyhole_cutter(
    cx: float,
    cz: float,
    y_back: float,
    orient: str = "portrait",
) -> mf.Manifold:
    """Carve a 100% support-free flush keyhole nail-hanger slot into the rear face (`Y = y_back`)."""
    def _circle(r: float, vc: float, segs: int = 20) -> mf.CrossSection:
        pts = [(r * math.cos(2 * math.pi * k / segs), vc + r * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
        return mf.CrossSection([pts])

    def _stadium(r: float, v0: float, v1: float, segs: int = 16) -> mf.CrossSection:
        pts = []
        for k in range(segs // 2 + 1):
            a = math.pi + math.pi * k / (segs // 2)
            pts.append((r * math.cos(a), v0 + r * math.sin(a)))
        for k in range(segs // 2 + 1):
            a = math.pi * k / (segs // 2)
            pts.append((r * math.cos(a), v1 + r * math.sin(a)))
        return mf.CrossSection([pts])

    entry_2d = _circle(4.2, 0.0) + _stadium(2.0, 0.0, 10.5)
    part1 = mf.Manifold.extrude(entry_2d, 2.4).translate([0.0, 0.0, -0.5])

    c_bot = mf.Manifold.extrude(_stadium(2.0, 0.0, 10.5), 0.05).translate([0.0, 0.0, 1.8])
    c_mid = mf.Manifold.extrude(_stadium(4.4, 0.0, 10.5), 0.05).translate([0.0, 0.0, 4.2])
    c_top = mf.Manifold.extrude(_stadium(0.4, 0.0, 10.5), 0.05).translate([0.0, 0.0, 8.2])
    part2 = mf.Manifold.hull(c_bot + c_mid) + mf.Manifold.hull(c_mid + c_top)
    local_cutter = part1 + part2

    if orient == "portrait":
        mat = np.array(
            [
                [1.0, 0.0, 0.0, cx],
                [0.0, 0.0, -1.0, y_back],
                [0.0, 1.0, 0.0, cz],
            ],
            dtype=np.float64,
        )
    else:
        mat = np.array(
            [
                [0.0, 1.0, 0.0, cx],
                [0.0, 0.0, -1.0, y_back],
                [-1.0, 0.0, 0.0, cz],
            ],
            dtype=np.float64,
        )
    return local_cutter.transform(mat)


def build_frame_chassis(
    spec: FrameSpec = DEFAULT_FRAME_SPEC,
    include_outer_rim: bool = True,
    include_inner_rim: bool = True,
    include_keyholes: bool = True,
    outer_rim_h: Optional[float] = None,
    inner_rim_h: Optional[float] = None,
) -> mf.Manifold:
    """
    Build the 100% watertight, support-free 4x6" picture frame structural chassis.
    Canonical CAD coords: `X in [-outer_w/2, +outer_w/2]`, `Z in [0, outer_h]`,
    flat rear face at `Y = +spec.y_back`, front sculptural deck at `Y = -spec.y_back`.
    """
    ow, oh = spec.outer_w, spec.outer_h
    sw, sh = spec.sight_w, spec.sight_h
    rw, rh = spec.rabbet_w, spec.rabbet_h
    yb, yf = spec.y_back, spec.y_front
    zm = spec.z_mid

    slab = _box_xyz(-0.5 * ow, +0.5 * ow, yf, yb, 0.0, oh)

    if include_outer_rim:
        rh_out = spec.outer_rim_h if outer_rim_h is None else float(outer_rim_h)
        w_out = spec.outer_rim_w
        r_base = _loft_rect_y(ow, oh, yf - rh_out * 0.65, ow, oh, yf + 0.2, zm)
        r_cap = _loft_rect_y(ow - 1.4, oh - 1.4, yf - rh_out, ow, oh, yf - rh_out * 0.65, zm)
        r_hole = _box_xyz(
            -0.5 * ow + w_out, +0.5 * ow - w_out,
            yf - rh_out - 1.0, yf + 1.0,
            w_out, oh - w_out,
        )
        slab = slab + ((r_base + r_cap) - r_hole)

    if include_inner_rim:
        rh_in = spec.inner_rim_h if inner_rim_h is None else float(inner_rim_h)
        w_in = spec.inner_rim_w
        iw_out = sw + 2.0 * w_in
        ih_out = sh + 2.0 * w_in
        ib = _loft_rect_y(iw_out, ih_out, yf - rh_in * 0.60, iw_out + 1.0, ih_out + 1.0, yf + 0.2, zm)
        ic = _loft_rect_y(iw_out - 1.2, ih_out - 1.2, yf - rh_in, iw_out, ih_out, yf - rh_in * 0.60, zm)
        slab = slab + (ib + ic)

    y_rab_end = yb - spec.rabbet_straight_depth
    y_bev_end = y_rab_end - spec.bevel_depth
    cut_rabbet = _box_xyz(-0.5 * rw, +0.5 * rw, y_rab_end, yb + 1.0, zm - 0.5 * rh, zm + 0.5 * rh)
    cut_bevel = _loft_rect_y(sw, sh, y_bev_end, rw, rh, y_rab_end + 0.05, zm)
    cut_sight = _box_xyz(-0.5 * sw, +0.5 * sw, yf - 25.0, y_bev_end + 0.05, zm - 0.5 * sh, zm + 0.5 * sh)
    frame = slab - (cut_rabbet + cut_bevel + cut_sight)

    y_p0 = yb - spec.lock_pocket_y_start
    y_p1 = y_p0 - spec.lock_pocket_y_thick
    y_p_roof = y_p1 - spec.lock_pocket_depth_x
    for side in (-1.0, +1.0):
        x_wall = side * (0.5 * rw - 0.3)
        x_deep = side * (0.5 * rw + spec.lock_pocket_depth_x)
        x0, x1 = min(x_wall, x_deep), max(x_wall, x_deep)
        for z_off in spec.lock_z_offsets:
            zc = zm + z_off
            hz = 0.5 * spec.lock_pocket_h_z
            p_box = _box_xyz(x0, x1, y_p1, y_p0, zc - hz, zc + hz)
            s_bot = _box_xyz(x0, x1, y_p1 - 0.04, y_p1 + 0.04, zc - hz, zc + hz)
            s_top = _box_xyz(x_wall - 0.05, x_wall + 0.05, y_p_roof - 0.04, y_p_roof + 0.04, zc - hz, zc + hz)
            p_roof = mf.Manifold.hull(s_bot + s_top)
            frame = frame - (p_box + p_roof)

    if include_keyholes:
        kh_port = _make_support_free_keyhole_cutter(cx=0.0, cz=oh - 26.0, y_back=yb, orient="portrait")
        kh_land = _make_support_free_keyhole_cutter(cx=0.5 * ow - 26.0, cz=zm, y_back=yb, orient="landscape")
        frame = frame - (kh_port + kh_land)

    return frame


def orient_frame_for_bed(frame_canon: mf.Manifold, spec: FrameSpec = DEFAULT_FRAME_SPEC) -> mf.Manifold:
    """
    Rotate canonical frame (`+Z` UP, `-Y` FRONT, `+Y` FLAT BACK) so the flat back rests
    dead-flat at `Z_bed = 0.00000 mm` with all sculpted relief facing `+Z` UP.
    """
    mat = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, -spec.z_mid],
            [0.0, -1.0, 0.0, spec.y_back],
        ],
        dtype=np.float64,
    )
    m = frame_canon.transform(mat)
    bb = m.bounding_box()
    if abs(bb[2]) > 1e-5:
        m = m.translate([0.0, 0.0, -float(bb[2])])
    return m


def _make_dovetail_socket_y(
    w_mouth: float,
    w_deep: float,
    depth_z: float,
    length_y: float,
) -> mf.Manifold:
    pts = [
        (-0.5 * w_deep, 0.0),
        (+0.5 * w_deep, 0.0),
        (+0.5 * w_mouth, depth_z),
        (-0.5 * w_mouth, depth_z),
    ]
    ex = mf.Manifold.extrude(mf.CrossSection([pts]), length_y)
    mat = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, -1.0, 0.5 * length_y],
            [0.0, 1.0, 0.0, 0.0],
        ],
        dtype=np.float64,
    )
    return ex.transform(mat)


def build_hardware_kit(spec: FrameSpec = DEFAULT_FRAME_SPEC) -> Dict[str, mf.Manifold]:
    """
    Build Plate 2 Precision Hardware Kit — all parts oriented flat-on-bed (`Z_min = 0.0`),
    100% support-free, zero screws/glue, 0.20 mm/side Goldilocks clearances:
      `Backplate` (with Primary Armorer's Shield `COSPLAY / DAD 3D`, 26 mm),
      `Lock_Bar_Left`, `Lock_Bar_Right`, and `Easel_Kickstand`.
    """
    bp_w = spec.rabbet_w - 0.60
    bp_h = spec.rabbet_h - 0.60
    bp_t = 2.0  # Leaves 2.8 mm inside the 4.8 mm rabbet so 2.4 mm lock bars seat 100% FLUSH!

    bp = mf.Manifold.cube([bp_w, bp_h, bp_t], center=False).translate([-0.5 * bp_w, -0.5 * bp_h, 0.0])

    # Non-colliding perimeter guide stops positioned OUTSIDE the ±52 mm bar travel envelope
    # (Y = ±56.5 mm end stops + inboard X = ±31.0 mm rail stops so bars slide smoothly without interference!)
    rail_h = 1.8
    for side in (-1.0, +1.0):
        x_in = side * 31.0
        for y_stop in (-56.5, +56.5):
            g_blk = mf.Manifold.cube([12.0, 3.5, rail_h], center=True).translate(
                [side * 42.0, y_stop, bp_t + 0.5 * rail_h - 0.05]
            )
            bp = bp + g_blk
        for y_in in (-24.0, +24.0):
            g_in = mf.Manifold.cube([3.2, 10.0, rail_h], center=True).translate(
                [x_in, y_in, bp_t + 0.5 * rail_h - 0.05]
            )
            bp = bp + g_in

    def _easel_pad_portrait(cx: float, cy: float) -> mf.Manifold:
        pad = mf.Manifold.cube([26.0, 22.0, 2.2], center=False).translate([cx - 13.0, cy - 11.0, bp_t - 0.05])
        slot = _make_dovetail_socket_y(w_mouth=12.4, w_deep=14.4, depth_z=2.1, length_y=18.0)
        slot = slot.translate([cx, cy - 3.0, bp_t - 0.05])
        return pad - slot

    bp = bp + _easel_pad_portrait(0.0, -36.0)
    # Centered landscape easel receiver along Y=0, placed at X=+11.5 mm (86.0 mm from +X landscape bottom edge!)
    bp = bp + _easel_pad_portrait(0.0, 0.0).rotate([0.0, 0.0, -90.0]).translate([+11.5, 0.0, 0.0])

    bp = apply_foundry_mark_to_flat_face(
        bp,
        center_xyz=(0.0, +38.0, bp_t),
        face_normal="+z",
        shield_width_mm=26.0,
        max_depth_mm=0.68,
        grid_step_mm=0.16,
    )

    def _build_lock_bar(mirror_x: bool = False) -> mf.Manifold:
        bar_len = 104.0
        spine_w = 10.0
        thick = 2.4
        spine = mf.Manifold.cube([spine_w, bar_len, thick], center=False).translate([-0.5 * spine_w, -0.5 * bar_len, 0.0])
        for yc in spec.lock_z_offsets:
            tw = spec.lock_pocket_h_z - 0.6
            tongue = mf.Manifold.cube([8.5, tw, thick], center=False).translate([0.5 * spine_w - 0.5, yc - 0.5 * tw, 0.0])
            tip_cut = mf.Manifold.cube([3.0, 3.0, thick + 2.0], center=True).rotate([0, 0, 45]).translate(
                [0.5 * spine_w + 8.0, yc + 0.5 * tw, 0.5 * thick]
            )
            tip_cut2 = mf.Manifold.cube([3.0, 3.0, thick + 2.0], center=True).rotate([0, 0, 45]).translate(
                [0.5 * spine_w + 8.0, yc - 0.5 * tw, 0.5 * thick]
            )
            spine = spine + (tongue - tip_cut - tip_cut2)
        # Flush recessed finger-grip grooves carved into top face (keeps total height 2.4 mm -> 100% flush inside rabbet!)
        for gy in (-6.0, 0.0, +6.0):
            notch = mf.Manifold.cube([6.5, 2.2, 0.9], center=True).translate([0.0, gy, thick - 0.35])
            spine = spine - notch
        bar = spine
        if mirror_x:
            bar = bar.rotate([0.0, 0.0, 180.0])
        bb = bar.bounding_box()
        return bar.translate([-0.5 * (bb[0] + bb[3]), -0.5 * (bb[1] + bb[4]), -bb[2]])

    lock_right = _build_lock_bar(mirror_x=False)
    lock_left = _build_lock_bar(mirror_x=True)

    th = math.radians(16.0)
    lu = 44.0
    lv = 86.0 - lu * math.tan(th)
    u_heel = 28.0
    v_heel = 86.0 - u_heel * math.tan(th)
    easel_poly = [
        (1.85, -8.5),
        (u_heel, -v_heel),
        (lu, -lv),
        (10.0, +6.0),
        (1.85, +8.5),
    ]
    strut = mf.Manifold.extrude(mf.CrossSection([easel_poly]), 11.9).translate([0.0, 0.0, 1.0])
    dt_deep = mf.Manifold.cube([0.08, 15.2, 13.9], center=False).translate([0.0, -7.6, 0.0])
    dt_neck = mf.Manifold.cube([0.08, 15.2, 11.9], center=False).translate([1.85, -7.6, 1.0])
    dt_head = mf.Manifold.hull(dt_deep + dt_neck)
    leg_flat = mf.Manifold.extrude(
        mf.CrossSection([[(6.0, -7.0), (u_heel, -v_heel), (lu, -lv), (10.0, +4.5)]]),
        13.9,
    )
    tri_cut = mf.Manifold.extrude(
        mf.CrossSection([[(11.5, -5.0), (23.5, -56.0), (31.0, -52.0)]]),
        20.0,
    ).translate([0.0, 0.0, -2.0])
    easel = (strut + dt_head + leg_flat) - tri_cut
    bb_e = easel.bounding_box()
    easel = easel.translate([-0.5 * (bb_e[0] + bb_e[3]), -0.5 * (bb_e[1] + bb_e[4]), -bb_e[2]])

    bb_b = bp.bounding_box()
    bp = bp.translate([-0.5 * (bb_b[0] + bb_b[3]), -0.5 * (bb_b[1] + bb_b[4]), -bb_b[2]])

    return {
        "Backplate": bp,
        "Lock_Bar_Left": lock_left,
        "Lock_Bar_Right": lock_right,
        "Easel_Kickstand": easel,
    }


def crop_concept_to_frame_bbox(
    concept_img: Path,
    out_cropped: Path,
    pad_px: int = 24,
    bg_rgb: Optional[Tuple[int, int, int]] = None,
) -> Path:
    """
    Detect the outer rectangular bounding box of a sculpted frame in a uniform-backdrop
    orthographic concept, crop tightly to the outer perimeter, and pad uniformly so
    border-floodfill foreground segmentation locks cleanly onto the frame.
    """
    im = Image.open(concept_img).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8)
    corners = np.vstack([
        arr[:12, :12].reshape(-1, 3),
        arr[:12, -12:].reshape(-1, 3),
        arr[-12:, :12].reshape(-1, 3),
        arr[-12:, -12:].reshape(-1, 3),
    ])
    bg = np.median(corners, axis=0)
    dist = np.linalg.norm(arr.astype(np.float32) - bg[None, None, :], axis=2)
    mask = (dist > 22.0).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    ys, xs = np.where(mask > 0)
    if len(ys) < 100:
        crop = im
    else:
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        crop = im.crop((x0, y0, x1, y1))

    if pad_px > 0:
        fill = bg_rgb if bg_rgb is not None else tuple(int(round(c)) for c in bg)
        canvas = Image.new("RGB", (crop.width + 2 * pad_px, crop.height + 2 * pad_px), fill)
        canvas.paste(crop, (pad_px, pad_px))
        crop = canvas

    out_cropped = Path(out_cropped)
    out_cropped.parent.mkdir(parents=True, exist_ok=True)
    crop.save(out_cropped)
    return out_cropped


def align_concept_sight_window(
    cropped_padded_img: Path,
    out_aligned_img: Path,
    pad_px: int = 24,
    spec: FrameSpec = DEFAULT_FRAME_SPEC,
) -> Path:
    """
    Detect the central rectangular photo sight window inside a tight-cropped frame concept
    and apply a smooth piecewise-linear XY warp so the concept's inner molding aligns
    0.00 mm exact to `spec.sight_w x spec.sight_h` inside `spec.outer_w x spec.outer_h`.
    """
    im = Image.open(cropped_padded_img).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8)
    if arr.shape[0] <= 2 * pad_px + 20 or arr.shape[1] <= 2 * pad_px + 20:
        out_aligned_img = Path(out_aligned_img)
        out_aligned_img.parent.mkdir(parents=True, exist_ok=True)
        im.save(out_aligned_img)
        return out_aligned_img

    inner = arr[pad_px : arr.shape[0] - pad_px, pad_px : arr.shape[1] - pad_px]
    ih, iw = inner.shape[:2]

    k_bg = min(10, max(1, int(pad_px)))
    bg = np.median(arr[:k_bg, :k_bg].reshape(-1, 3), axis=0)
    dist = np.linalg.norm(inner.astype(np.float32) - bg[None, None, :], axis=2)
    # Also tolerate slightly shaded inner background (e.g. shadow cast inside the frame cavity)
    center_patch = inner[int(ih * 0.42) : int(ih * 0.58), int(iw * 0.42) : int(iw * 0.58)]
    center_bg = np.median(center_patch.reshape(-1, 3), axis=0)
    dist_center = np.linalg.norm(inner.astype(np.float32) - center_bg[None, None, :], axis=2)
    is_bg_like = (dist < 32.0) | ((np.linalg.norm(center_bg - bg) < 48.0) & (dist_center < 24.0))
    dark = is_bg_like.astype(np.uint8)

    _, labels = cv2.connectedComponents(dark)
    center_lbl = int(labels[ih // 2, iw // 2])
    out_aligned_img = Path(out_aligned_img)
    out_aligned_img.parent.mkdir(parents=True, exist_ok=True)
    if center_lbl <= 0:
        im.save(out_aligned_img)
        return out_aligned_img

    hole = labels == center_lbl
    ys, xs = np.where(hole)
    sx0 = float(np.percentile(xs, 1.5))
    sx1 = float(np.percentile(xs, 98.5))
    sy0 = float(np.percentile(ys, 1.5))
    sy1 = float(np.percentile(ys, 98.5))

    # Sanity guard: ignore degenerate/over-flooded center regions
    w_frac = (sx1 - sx0) / max(1.0, float(iw))
    h_frac = (sy1 - sy0) / max(1.0, float(ih))
    if not (0.14 <= w_frac <= 0.80 and 0.14 <= h_frac <= 0.82):
        im.save(out_aligned_img)
        return out_aligned_img

    # Resample output strictly to exact `spec.outer_w / spec.outer_h` aspect ratio so BOTH
    # outer perimeter AND inner sight window align 0.00 mm exact to `FrameSpec` (zero rail drift!)
    out_h = int(ih)
    out_w = max(32, int(round(float(out_h) * (float(spec.outer_w) / float(spec.outer_h)))))

    tx0 = (0.5 * (spec.outer_w - spec.sight_w) / spec.outer_w) * (out_w - 1)
    tx1 = (1.0 - 0.5 * (spec.outer_w - spec.sight_w) / spec.outer_w) * (out_w - 1)
    ty0 = (0.5 * (spec.outer_h - spec.sight_h) / spec.outer_h) * (out_h - 1)
    ty1 = (1.0 - 0.5 * (spec.outer_h - spec.sight_h) / spec.outer_h) * (out_h - 1)

    dx = np.arange(out_w, dtype=np.float32)
    dy = np.arange(out_h, dtype=np.float32)
    map_x_1d = np.interp(dx, [0.0, tx0, tx1, float(out_w - 1)], [0.0, sx0, sx1, float(iw - 1)]).astype(np.float32)
    map_y_1d = np.interp(dy, [0.0, ty0, ty1, float(out_h - 1)], [0.0, sy0, sy1, float(ih - 1)]).astype(np.float32)
    map_x, map_y = np.meshgrid(map_x_1d, map_y_1d)
    warped = cv2.remap(inner, map_x, map_y, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    bg_rgb = tuple(int(round(c)) for c in bg)
    canvas = Image.new("RGB", (out_w + 2 * pad_px, out_h + 2 * pad_px), bg_rgb)
    canvas.paste(Image.fromarray(warped), (pad_px, pad_px))
    canvas.save(out_aligned_img)
    return out_aligned_img


def self_test_frame_kit(out_dir: Path, spec: FrameSpec = DEFAULT_FRAME_SPEC) -> Dict[str, dict]:
    """Build & watertight-audit the bare frame chassis + full hardware kit."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report: Dict[str, dict] = {}

    chassis_bed = orient_frame_for_bed(build_frame_chassis(spec), spec)
    stl_c = out_dir / "Frame_Chassis_Bare_Bed.stl"
    export_binary_stl_from_manifold(chassis_bed, stl_c)
    report["Frame_Chassis_Bare_Bed"] = audit_prop_stl(stl_c)

    for name, m in build_hardware_kit(spec).items():
        p = out_dir / f"Hardware_{name}.stl"
        export_binary_stl_from_manifold(m, p)
        report[name] = audit_prop_stl(p)
    return report


__all__ = [
    "DEFAULT_FRAME_SPEC",
    "FrameSpec",
    "align_concept_sight_window",
    "build_frame_chassis",
    "build_hardware_kit",
    "crop_concept_to_frame_bbox",
    "orient_frame_for_bed",
    "self_test_frame_kit",
]
