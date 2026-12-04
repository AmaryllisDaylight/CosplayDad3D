#!/usr/bin/env python3
r"""
Generate `1:1` Laser-Cutting Files (`.svg`, `.dxf`) + Printable `1:1` Templates & Maker Guide (`.pdf`, `.docx`)
for `MW_62_Dottore_Mask`
===============================================================================================================
Reads the exact unfolded 3D visor coordinates from `04_Blender_Working/visor_2d_1to1.json`, aligns & enforces
exact `0.001 mm` bilateral mirror symmetry, and generates in `08_Visor_LaserCut_And_Templates/`:
  1. `Dottore_Mask_Visor_LaserCut_CutOnly_1to1.svg`    — Pure single-path 1:1 mm outer cut vector (Glowforge/Cricut/xTool/LightBurn ready)
  2. `Dottore_Mask_Visor_LaserCut_WithGuides_1to1.svg` — 1:1 mm cut path (#FF0000) + non-cut alignment guides & 100mm scale bar (#0055FF)
  3. `Dottore_Mask_Visor_LaserCut_1to1.dxf`            — R2010 mm CAD file (`CUT_OUTER` closed LWPOLYLINE + `REF_GUIDES_DO_NOT_CUT` layer)
  4. `Dottore_Mask_Visor_Template_And_Guide_1to1.pdf`  — Vector Maker Assembly Guide + 100% 1:1 Actual-Size Printable Cut Template
  5. `Dottore_Mask_Assembly_And_1to1_Template.docx`    — Word Document Maker & Assembly Guide + Calibrated 1:1 Printable Cut Template
  6. `MAKER_INSTRUCTIONS.md`                           — Clean Markdown quick-reference & MakerWorld assembly copy
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from shutil import copy2
import numpy as np


def smooth_open_or_closed(pts: np.ndarray, closed: bool = True, passes: int = 3) -> np.ndarray:
    p = pts.copy()
    for _ in range(passes):
        if closed:
            p = 0.22 * np.roll(p, 1, axis=0) + 0.56 * p + 0.22 * np.roll(p, -1, axis=0)
            p = -0.10 * np.roll(p, 1, axis=0) + 1.20 * p - 0.10 * np.roll(p, -1, axis=0)
        else:
            nxt = p.copy()
            nxt[1:-1] = 0.22 * p[:-2] + 0.56 * p[1:-1] + 0.22 * p[2:]
            p = nxt
    return p


def canonicalize_and_symmetrize_visor(raw_data: dict) -> dict:
    """
    Rotates the conformal 2D unfold so left & right halves are perfectly level (`0.000 deg` tilt),
    then mirror-symmetrizes the outer cut boundary, lip overlap guide, and eye guides to `< 0.001 mm`!
    """
    outer = np.array(raw_data["outer_cut_loop_mm"], dtype=np.float64)
    lip = np.array(raw_data["lip_overlap_guide_mm"], dtype=np.float64)
    eye_r = np.array(raw_data["eye_right_guide_mm"], dtype=np.float64)
    eye_l = np.array(raw_data["eye_left_guide_mm"], dtype=np.float64)

    # Determine exact tilt angle from the symmetric eye_l vs eye_r centroids!
    c_l = eye_l.mean(axis=0)
    c_r = eye_r.mean(axis=0)
    tilt_ang = math.atan2(float(c_r[1] - c_l[1]), float(c_r[0] - c_l[0]))
    ca, sa = math.cos(-tilt_ang), math.sin(-tilt_ang)
    rot = np.array([[ca, -sa], [sa, ca]], dtype=np.float64)
    mid_eye = 0.5 * (c_l + c_r)

    def apply_rot(arr: np.ndarray) -> np.ndarray:
        q = (arr - mid_eye) @ rot.T
        return q

    outer_r = apply_rot(outer)
    lip_r = apply_rot(lip)
    eye_r_rot = apply_rot(eye_r)
    eye_l_rot = apply_rot(eye_l)

    # Enforce exact bilateral symmetry on `outer_r`:
    # Find bottom tip (min V near U=0) and top V-notch (local min V near U=0 on upper edge)
    near_mid = np.where(np.abs(outer_r[:, 0]) < 8.0)[0]
    i_bot = near_mid[np.argmin(outer_r[near_mid, 1])]
    # Roll outer_r so index 0 is bottom tip (`U = 0`)
    outer_r = np.roll(outer_r, -i_bot, axis=0)
    # Ensure CCW (going right `+U` first after index 0)
    if outer_r[min(5, len(outer_r) - 1), 0] < 0.0:
        outer_r = np.vstack([outer_r[0:1], outer_r[1:][::-1]])

    # Find top center V-notch index (`U` crosses from `+` to `-` on upper path!)
    cross_candidates = [i for i in range(len(outer_r) // 4, 3 * len(outer_r) // 4) if abs(outer_r[i, 0]) < 8.0]
    i_top = min(cross_candidates, key=lambda idx: abs(outer_r[idx, 0]))

    right_half = outer_r[: i_top + 1].copy()  # from bottom tip (0, vmin) around right wing to top V-notch (0, v_notch)
    left_half_rev = outer_r[i_top:].copy()
    left_half_rev = np.vstack([left_half_rev, outer_r[0:1]])[::-1]  # also bottom tip -> left wing -> top V-notch

    # Resample both halves by normalized arc-length (220 points per side) and mirror-average!
    def resample_open(curve: np.ndarray, n_pts: int) -> np.ndarray:
        ds = np.hypot(np.diff(curve[:, 0]), np.diff(curve[:, 1]))
        s = np.concatenate([[0.0], np.cumsum(ds)])
        s /= max(s[-1], 1e-12)
        t = np.linspace(0.0, 1.0, n_pts)
        return np.column_stack([np.interp(t, s, curve[:, 0]), np.interp(t, s, curve[:, 1])])

    rh_u = resample_open(right_half, 220)
    lh_u = resample_open(left_half_rev, 220)
    avg_u = 0.5 * (rh_u[:, 0] + (-lh_u[:, 0]))
    avg_v = 0.5 * (rh_u[:, 1] + lh_u[:, 1])
    avg_u[0] = 0.0
    avg_u[-1] = 0.0

    rh_clean = smooth_open_or_closed(np.column_stack([avg_u, avg_v]), closed=False, passes=3)
    rh_clean[0, 0] = 0.0
    rh_clean[-1, 0] = 0.0
    lh_clean = rh_clean[1:-1][::-1].copy()
    lh_clean[:, 0] *= -1.0
    outer_sym = np.vstack([rh_clean, lh_clean])

    # Symmetrize `lip_r` (runs left-to-right)
    lip_u_rs = resample_open(lip_r, 181)
    half_n = len(lip_u_rs) // 2
    for k in range(half_n):
        um = 0.5 * (abs(lip_u_rs[k, 0]) + abs(lip_u_rs[-1 - k, 0]))
        vm = 0.5 * (lip_u_rs[k, 1] + lip_u_rs[-1 - k, 1])
        lip_u_rs[k] = [-um, vm]
        lip_u_rs[-1 - k] = [+um, vm]
    lip_u_rs[half_n, 0] = 0.0

    # Mirror `eye_r_rot` & `eye_l_rot` cleanly
    eye_r_sym = eye_r_rot.copy()
    eye_l_sym = eye_r_sym.copy()
    eye_l_sym[:, 0] *= -1.0
    eye_l_sym = eye_l_sym[::-1]

    # Shift V so bottom tip is strictly at `(0.0, 0.0)`!
    vmin = float(outer_sym[:, 1].min())
    for arr in (outer_sym, lip_u_rs, eye_r_sym, eye_l_sym):
        arr[:, 1] -= vmin

    nose_sym = np.column_stack([np.zeros(25), np.linspace(1.5, float(lip_u_rs[half_n, 1]) - 1.0, 25)])

    out_data = dict(raw_data)
    out_data["flat_visor_span_mm"] = dict(raw_data["flat_visor_span_mm"])
    out_data["flat_visor_span_mm"]["width_mm"] = round(float(outer_sym[:, 0].max() - outer_sym[:, 0].min()), 2)
    out_data["flat_visor_span_mm"]["height_mm"] = round(float(outer_sym[:, 1].max() - outer_sym[:, 1].min()), 2)
    out_data["outer_cut_loop_mm"] = outer_sym.round(4).tolist()
    out_data["lip_overlap_guide_mm"] = lip_u_rs.round(4).tolist()
    out_data["eye_right_guide_mm"] = eye_r_sym.round(4).tolist()
    out_data["eye_left_guide_mm"] = eye_l_sym.round(4).tolist()
    out_data["nose_center_guide_mm"] = nose_sym.round(4).tolist()
    return out_data


def build_svg_files(data: dict, out_dir: Path) -> tuple[Path, Path]:
    outer = np.array(data["outer_cut_loop_mm"], dtype=np.float64)
    lip = np.array(data["lip_overlap_guide_mm"], dtype=np.float64)
    eye_r = np.array(data["eye_right_guide_mm"], dtype=np.float64)
    eye_l = np.array(data["eye_left_guide_mm"], dtype=np.float64)
    nose = np.array(data["nose_center_guide_mm"], dtype=np.float64)

    margin = 10.0
    umin, vmin = float(outer[:, 0].min()), float(outer[:, 1].min())
    umax, vmax = float(outer[:, 0].max()), float(outer[:, 1].max())
    w_mm = (umax - umin) + 2.0 * margin
    h_mm = (vmax - vmin) + 2.0 * margin + 16.0

    def to_svg_xy(pts: np.ndarray, closed: bool = False) -> str:
        coords = [f"{(p[0] - umin + margin):.3f},{(vmax - p[1] + margin):.3f}" for p in pts]
        d = "M " + " L ".join(coords)
        if closed:
            d += " Z"
        return d

    w_cut = (umax - umin) + 10.0
    h_cut = (vmax - vmin) + 10.0
    coords_cut = [f"{(p[0] - umin + 5.0):.3f},{(vmax - p[1] + 5.0):.3f}" for p in outer]
    d_cut = "M " + " L ".join(coords_cut) + " Z"

    svg_cut_only = f"""<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="{w_cut:.3f}mm" height="{h_cut:.3f}mm"
     viewBox="0 0 {w_cut:.3f} {h_cut:.3f}">
  <g id="LASER_CUT_OUTER">
    <path d="{d_cut}" fill="none" stroke="#FF0000" stroke-width="0.15" stroke-linejoin="round"/>
  </g>
</svg>
"""
    p_cut_only = out_dir / "Dottore_Mask_Visor_LaserCut_CutOnly_1to1.svg"
    p_cut_only.write_text(svg_cut_only, encoding="utf-8")

    bar_y = vmax - vmin + margin + 9.0
    bar_x0 = 0.5 * w_mm - 50.0
    bar_x1 = 0.5 * w_mm + 50.0

    svg_guides = f"""<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="{w_mm:.3f}mm" height="{h_mm:.3f}mm"
     viewBox="0 0 {w_mm:.3f} {h_mm:.3f}">
  <g id="REF_GUIDES_DO_NOT_CUT" fill="none" stroke="#0055FF" stroke-width="0.25">
    <path id="V_Crest_Lip_Overlap_Line" d="{to_svg_xy(lip, False)}" stroke-dasharray="2.2,1.4"/>
    <path id="Eye_Window_Right_Ref" d="{to_svg_xy(eye_r, True)}" stroke="#008855" stroke-dasharray="1.2,1.2"/>
    <path id="Eye_Window_Left_Ref" d="{to_svg_xy(eye_l, True)}" stroke="#008855" stroke-dasharray="1.2,1.2"/>
    <path id="Nose_Centerline_Ref" d="{to_svg_xy(nose, False)}" stroke="#888888" stroke-dasharray="3.0,1.5"/>
    <line x1="{bar_x0:.3f}" y1="{bar_y:.3f}" x2="{bar_x1:.3f}" y2="{bar_y:.3f}" stroke="#222222" stroke-width="0.35"/>
    <line x1="{bar_x0:.3f}" y1="{bar_y-2.0:.3f}" x2="{bar_x0:.3f}" y2="{bar_y+2.0:.3f}" stroke="#222222" stroke-width="0.35"/>
    <line x1="{bar_x1:.3f}" y1="{bar_y-2.0:.3f}" x2="{bar_x1:.3f}" y2="{bar_y+2.0:.3f}" stroke="#222222" stroke-width="0.35"/>
    <text x="{0.5*w_mm:.3f}" y="{bar_y+4.5:.3f}" font-family="Arial, sans-serif" font-size="3.2" fill="#222222" stroke="none" text-anchor="middle">100.0 mm Calibration Scale Bar (Symmetric Visor Span: {umax-umin:.1f} x {vmax-vmin:.1f} mm)</text>
  </g>
  <g id="LASER_CUT_OUTER">
    <path d="{to_svg_xy(outer, True)}" fill="none" stroke="#FF0000" stroke-width="0.20" stroke-linejoin="round"/>
  </g>
</svg>
"""
    p_guides = out_dir / "Dottore_Mask_Visor_LaserCut_WithGuides_1to1.svg"
    p_guides.write_text(svg_guides, encoding="utf-8")
    return p_cut_only, p_guides


def build_dxf_file(data: dict, out_dir: Path) -> Path:
    import ezdxf

    outer = np.array(data["outer_cut_loop_mm"], dtype=np.float64)
    lip = np.array(data["lip_overlap_guide_mm"], dtype=np.float64)
    eye_r = np.array(data["eye_right_guide_mm"], dtype=np.float64)
    eye_l = np.array(data["eye_left_guide_mm"], dtype=np.float64)
    nose = np.array(data["nose_center_guide_mm"], dtype=np.float64)

    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4
    doc.header["$MEASUREMENT"] = 1

    doc.layers.add("CUT_OUTER", color=1)
    doc.layers.add("REF_GUIDES_DO_NOT_CUT", color=5)

    msp = doc.modelspace()
    msp.add_lwpolyline([(float(x), float(y)) for x, y in outer], close=True, dxfattribs={"layer": "CUT_OUTER"})
    msp.add_lwpolyline([(float(x), float(y)) for x, y in lip], close=False, dxfattribs={"layer": "REF_GUIDES_DO_NOT_CUT"})
    msp.add_lwpolyline([(float(x), float(y)) for x, y in eye_r], close=True, dxfattribs={"layer": "REF_GUIDES_DO_NOT_CUT"})
    msp.add_lwpolyline([(float(x), float(y)) for x, y in eye_l], close=True, dxfattribs={"layer": "REF_GUIDES_DO_NOT_CUT"})
    msp.add_lwpolyline([(float(x), float(y)) for x, y in nose], close=False, dxfattribs={"layer": "REF_GUIDES_DO_NOT_CUT"})

    msp.add_line((-50.0, -12.0), (50.0, -12.0), dxfattribs={"layer": "REF_GUIDES_DO_NOT_CUT"})
    msp.add_line((-50.0, -14.0), (-50.0, -10.0), dxfattribs={"layer": "REF_GUIDES_DO_NOT_CUT"})
    msp.add_line((50.0, -14.0), (50.0, -10.0), dxfattribs={"layer": "REF_GUIDES_DO_NOT_CUT"})

    p_dxf = out_dir / "Dottore_Mask_Visor_LaserCut_1to1.dxf"
    doc.saveas(str(p_dxf))
    return p_dxf


def render_high_dpi_1to1_template_png(data: dict, out_png: Path, dpi: int = 300) -> tuple[float, float]:
    from PIL import Image, ImageDraw, ImageFont

    outer = np.array(data["outer_cut_loop_mm"], dtype=np.float64)
    lip = np.array(data["lip_overlap_guide_mm"], dtype=np.float64)
    eye_r = np.array(data["eye_right_guide_mm"], dtype=np.float64)
    eye_l = np.array(data["eye_left_guide_mm"], dtype=np.float64)
    nose = np.array(data["nose_center_guide_mm"], dtype=np.float64)

    box_w_mm = 245.0
    box_h_mm = 178.0
    px_per_mm = dpi / 25.4
    W = int(round(box_w_mm * px_per_mm))
    H = int(round(box_h_mm * px_per_mm))

    im = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(im)

    try:
        f_hdr = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 35)
        f_sub = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 24)
        f_sm = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 21)
    except Exception:
        f_hdr = ImageFont.load_default()
        f_sub = f_hdr
        f_sm = f_hdr

    vmax = float(outer[:, 1].max())
    cx_mm = 0.5 * box_w_mm
    top_pad_mm = 18.0

    def m2p(u_mm: float, v_mm: float) -> tuple[int, int]:
        x_mm = cx_mm + u_mm
        y_mm = top_pad_mm + (vmax - v_mm)
        return int(round(x_mm * px_per_mm)), int(round(y_mm * px_per_mm))

    b0 = (int(round(2.0 * px_per_mm)), int(round(2.0 * px_per_mm)))
    b1 = (int(round((box_w_mm - 2.0) * px_per_mm)), int(round((box_h_mm - 2.0) * px_per_mm)))
    dr.rectangle([b0, b1], outline=(180, 180, 180), width=2)

    dr.text(
        (int(round(8.0 * px_per_mm)), int(round(4.2 * px_per_mm))),
        "DOTTORE MASK — 1:1 ACTUAL-SIZE VISOR CUT TEMPLATE (@CosplayDad3D)",
        fill=(15, 20, 30),
        font=f_hdr,
    )
    dr.text(
        (int(round(8.0 * px_per_mm)), int(round(9.0 * px_per_mm))),
        "IMPORTANT: Print at '100% / Actual Size' (DO NOT select 'Fit to Page'). Verify 100.0 mm & 1.00 inch rulers below before cutting!",
        fill=(185, 25, 25),
        font=f_sm,
    )

    for eye_arr, lbl in [(eye_l, "LEFT EYE\n(DO NOT CUT)"), (eye_r, "RIGHT EYE\n(DO NOT CUT)")]:
        e_pts = [m2p(x, y) for x, y in eye_arr] + [m2p(eye_arr[0, 0], eye_arr[0, 1])]
        for i in range(len(e_pts) - 1):
            p0, p1 = np.array(e_pts[i]), np.array(e_pts[i + 1])
            seg_l = np.linalg.norm(p1 - p0)
            n_d = max(1, int(seg_l / 14))
            for k in range(0, n_d, 2):
                a = tuple((p0 + (p1 - p0) * (k / n_d)).astype(int))
                b = tuple((p0 + (p1 - p0) * min(1.0, (k + 0.6) / n_d)).astype(int))
                dr.line([a, b], fill=(25, 135, 95), width=3)
        ec = m2p(float(eye_arr[:, 0].mean()), float(eye_arr[:, 1].mean()))
        dr.text((ec[0] - 58, ec[1] - 20), lbl, fill=(25, 135, 95), font=f_sm)

    lip_pts = [m2p(x, y) for x, y in lip]
    for i in range(0, len(lip_pts) - 1, 2):
        dr.line([lip_pts[i], lip_pts[i + 1]], fill=(0, 90, 220), width=4)

    n_pts = [m2p(x, y) for x, y in nose]
    for i in range(0, len(n_pts) - 1, 2):
        dr.line([n_pts[i], n_pts[i + 1]], fill=(130, 130, 130), width=2)

    out_pts = [m2p(x, y) for x, y in outer] + [m2p(outer[0, 0], outer[0, 1])]
    dr.line(out_pts, fill=(0, 0, 0), width=6)

    # Place Tuck Tab callout cleanly in open white V-space ABOVE the center V-notch with pointer line!
    mid_lip_v = float(lip[len(lip) // 2, 1])
    lbl_pt = m2p(0.0, mid_lip_v + 68.0)
    tgt_pt = m2p(-18.0, float(lip[int(len(lip) * 0.36), 1]) + 2.2)
    dr.text(
        (lbl_pt[0] - 235, lbl_pt[1] - 26),
        "4.4 mm TUCK MARGIN (Between solid black cut line & dashed blue line)",
        fill=(0, 80, 200),
        font=f_sm,
    )
    dr.text(
        (lbl_pt[0] - 185, lbl_pt[1] + 2),
        "Slides UP behind the 3D-printed Silver V-Crest Lip!",
        fill=(0, 80, 200),
        font=f_sm,
    )
    dr.line([(lbl_pt[0] - 40, lbl_pt[1] + 32), tgt_pt], fill=(0, 90, 220), width=3)

    ry_mm = box_h_mm - 12.5
    rx0_mm = 16.0
    rx1_mm = 116.0
    y_px = int(round(ry_mm * px_per_mm))
    x0_px = int(round(rx0_mm * px_per_mm))
    x1_px = int(round(rx1_mm * px_per_mm))
    dr.line([(x0_px, y_px), (x1_px, y_px)], fill=(0, 0, 0), width=5)
    for mm_tick in range(0, 101, 10):
        xt = int(round((rx0_mm + mm_tick) * px_per_mm))
        th = 18 if mm_tick % 50 == 0 else 11
        dr.line([(xt, y_px - th), (xt, y_px + th)], fill=(0, 0, 0), width=3)
    dr.text((x0_px, y_px + 20), "EXACT 100.0 mm (10.0 cm) CALIBRATION RULER", fill=(0, 0, 0), font=f_sub)

    sq_x = int(round(202.0 * px_per_mm))
    sq_y = int(round((box_h_mm - 32.0) * px_per_mm))
    sq_w = int(round(25.4 * px_per_mm))
    dr.rectangle([sq_x, sq_y, sq_x + sq_w, sq_y + sq_w], outline=(0, 0, 0), width=4)
    dr.text((sq_x - 35, sq_y + sq_w + 6), "1.00 INCH (25.4 mm)", fill=(0, 0, 0), font=f_sm)

    im.save(str(out_png), dpi=(dpi, dpi))
    return box_w_mm, box_h_mm


def build_pdf_guide_and_1to1_template(data: dict, mw_dir: Path, out_dir: Path) -> Path:
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib.units import inch, mm
    from reportlab.pdfgen import canvas

    p_pdf = out_dir / "Dottore_Mask_Visor_Template_And_Guide_1to1.pdf"
    page_w, page_h = landscape(letter)
    c = canvas.Canvas(str(p_pdf), pagesize=(page_w, page_h))
    c.setTitle("Dottore Mask - Maker Assembly Guide & 1:1 Visor Cut Template (@CosplayDad3D)")

    md = data["mask_dims_mm"]
    fs = data["flat_visor_span_mm"]

    # PAGE 1
    c.setFillColorRGB(0.08, 0.11, 0.17)
    c.rect(0, page_h - 22 * mm, page_w, 22 * mm, fill=1, stroke=0)
    c.setFillColorRGB(1.0, 1.0, 1.0)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(12 * mm, page_h - 11 * mm, "MW_62 DOTTORE COSPLAY MASK — MAKER & VISOR ASSEMBLY GUIDE")
    c.setFont("Helvetica", 10)
    c.setFillColorRGB(0.68, 0.86, 1.0)
    c.drawString(
        12 * mm,
        page_h - 17.5 * mm,
        f"@CosplayDad3D  |  3D-Printed Frame ({md['outer_temple_width_mm']} x {md['height_mm']} mm, {md['clear_inner_temple_width_mm']} mm Clear Temple Fit) + Tinted See-Through Visor Sheet",
    )

    y_cur = page_h - 31 * mm
    left_x = 12 * mm

    sections = [
        (
            "1. WHAT YOU NEED (BILL OF MATERIALS)",
            [
                "• 3D-Printed Mask + Wig-Safe Strap Clasp Kit (in 05_Final_STL_Under500k/):",
                "    - Dottore_Mask_Visor_StrapBridges_mm.stl + Dottore_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm.stl (or _1in_25mm.stl)",
                "      Prints a flat 3.2 mm Snag-Free G-Hook + Catch + 2x No-Sew Tri-Glides so straps hook UNDER a styled wig!",
                "• Dark Tinted See-Through Flexible Plastic Sheet (0.4 mm – 1.0 mm thick, min 240 x 150 mm piece):",
                "    - Best Options: Hobart 770580 Smoke Face-Shield Lens (cut w/ scissors), OR 0.5 mm (0.020\") Clear PETG",
                "      sheet (laser-safe!) laminated on the inside with 5%–15% VLT black automotive window-tint film.",
                "• Elastic Roll Only (Zero Buckles or Sewing Needed!): ~20 inches of 3/4\" (20 mm) or 1\" (25 mm) black elastic.",
                "• Visor Tape & Pads: 3M VHB 4905 thin clear tape (NEVER use superglue — fumes fog visors!) + 2 mm EVA foam.",
            ],
        ),
        (
            "2. RECOMMENDED 3D PRINT & PAINT WORKFLOW (PAINT BEFORE INSERTING VISOR!)",
            [
                "• Slicer Settings: 0.16 mm layer height, 3 wall loops, 15% Gyroid infill. Orient upright tilted ~18°–22° back.",
                "• Supports: Organic Tree Supports — 'On Build Plate Only'! Because the 5.2 x 1.65 mm V-Crest tuck-slot opens",
                "  downward toward a 45° self-bridging roof, ZERO supports grow inside the visor slot!",
                "• Paint Colorway (Paint & clear-coat 100% BEFORE installing the black plastic visor — zero masking needed!):",
                "    1) Interior Face Side + Recessed Front Visor Bed (Nose & Temple Backing): Matte Black primer/paint.",
                "    2) Upper V-Crest Shield & Overhanging Visor Lip: Pale Ice-Blue / Metallic Silver-Blue + black panel lines.",
                "    3) Top Finial Arch Crown: Metallic Gold.",
                "    4) Center 4-Point Star & Lower 3.2 mm Cheek-Arch Trim Rim: Metallic Cobalt / Cryo Blue!",
            ],
        ),
        (
            "3. CUTTING & TUCK-IN VISOR ASSEMBLY (5 MINUTES)",
            [
                f"• Option A (Laser Cutter / Cricut): Cut Dottore_Mask_Visor_LaserCut_CutOnly_1to1.svg or .dxf ({fs['width_mm']} x {fs['height_mm']} mm).",
                "• Option B (Scissors / Craft Knife): Print Page 2 of this PDF at '100% Actual Size'. Verify the 100.0 mm ruler",
                "  with a physical ruler, tape the paper template onto your tinted plastic sheet (keep protective film on!), and",
                "  cut cleanly along the solid black outer line with sharp curved Lexan/heavy scissors or an X-Acto knife.",
                "  DO NOT cut out the dotted eye-window zones — the dark tinted sheet stays continuous across the eye holes!",
                "• Dry-Fit & Tuck: Peel protective film, gently flex across the nose line, and slide the top 4.4 mm V-edge",
                "  UP behind the overhanging Silver V-Crest Lip! Check that the curved lower arches sit right above the",
                "  3.2 mm metallic-blue cheek trim, then press onto 3M VHB tape placed ONLY on the solid nose & temple backing.",
                "• No-Sew Wig-Safe Split Strap Setup: Cut TWO 10\"–11\" elastic strips. Loop each temple end through a printed",
                "  Tri-Glide Slider -> through the mask's Hidden Temple Bridge -> back through the Tri-Glide. Thread the two rear",
                "  ends through the Dual-Slot Male G-Hook (left) & Female Catch (right) — wrap under your wig & click together!",
            ],
        ),
    ]

    for sec_title, lines in sections:
        c.setFillColorRGB(0.06, 0.28, 0.58)
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(left_x, y_cur, sec_title)
        y_cur -= 4.6 * mm
        c.setFillColorRGB(0.12, 0.14, 0.18)
        c.setFont("Helvetica", 8.6)
        for ln in lines:
            c.drawString(left_x + 1.5 * mm, y_cur, ln)
            y_cur -= 3.95 * mm
        y_cur -= 2.2 * mm

    asm_img = mw_dir / "07_Real_Print_Photos" / "01_Dottore_Mask_Assembled_Visor_Concept.jpg"
    ver_img = mw_dir / "07_Real_Print_Photos" / "03_Dottore_Mask_Verify_VisorLip_And_EyeHoles.png"
    rx = 193 * mm
    if asm_img.exists():
        c.drawImage(str(asm_img), rx, page_h - 108 * mm, width=76 * mm, height=76 * mm, preserveAspectRatio=True)
        c.setFont("Helvetica-Bold", 8.2)
        c.setFillColorRGB(0.15, 0.20, 0.28)
        c.drawCentredString(rx + 38 * mm, page_h - 112 * mm, "Assembled Preview: Tinted Visor Tucked Under Crest Lip")
    if ver_img.exists():
        c.drawImage(str(ver_img), rx, page_h - 196 * mm, width=76 * mm, height=79 * mm, preserveAspectRatio=True)

    c.showPage()

    # PAGE 2: 100% 1:1 SYMMETRIC VECTOR VISOR CUT TEMPLATE
    outer = np.array(data["outer_cut_loop_mm"], dtype=np.float64)
    lip = np.array(data["lip_overlap_guide_mm"], dtype=np.float64)
    eye_r = np.array(data["eye_right_guide_mm"], dtype=np.float64)
    eye_l = np.array(data["eye_left_guide_mm"], dtype=np.float64)
    nose = np.array(data["nose_center_guide_mm"], dtype=np.float64)

    ox = 0.5 * page_w + 3.0 * mm  # slight right offset so left vertical 100mm check bar has generous margin!
    oy = 31.0 * mm

    c.setFillColorRGB(0.10, 0.12, 0.16)
    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(0.5 * page_w, page_h - 11 * mm, "DOTTORE MASK — 1:1 ACTUAL-SIZE VISOR CUT TEMPLATE (@CosplayDad3D)")
    c.setFillColorRGB(0.78, 0.08, 0.08)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawCentredString(
        0.5 * page_w,
        page_h - 16.5 * mm,
        "PRINT AT '100% / ACTUAL SIZE' (DO NOT SELECT 'FIT TO PAGE') — VERIFY 100.0 mm & 4.00 INCH RULERS BELOW!",
    )

    c.saveState()
    c.setStrokeColorRGB(0.08, 0.52, 0.35)
    c.setLineWidth(0.8)
    c.setDash(3, 3)
    for eye_arr, lbl in [(eye_l, "LEFT EYE (DO NOT CUT)"), (eye_r, "RIGHT EYE (DO NOT CUT)")]:
        p = c.beginPath()
        p.moveTo(ox + float(eye_arr[0, 0]) * mm, oy + float(eye_arr[0, 1]) * mm)
        for x, y in eye_arr[1:]:
            p.lineTo(ox + float(x) * mm, oy + float(y) * mm)
        p.close()
        c.drawPath(p, stroke=1, fill=0)
        c.setFillColorRGB(0.08, 0.52, 0.35)
        c.setFont("Helvetica-Bold", 6.8)
        c.drawCentredString(ox + float(eye_arr[:, 0].mean()) * mm, oy + float(eye_arr[:, 1].mean()) * mm - 1.5, lbl)
    c.restoreState()

    c.saveState()
    c.setStrokeColorRGB(0.0, 0.35, 0.85)
    c.setLineWidth(1.0)
    c.setDash(5, 3)
    p_lip = c.beginPath()
    p_lip.moveTo(ox + float(lip[0, 0]) * mm, oy + float(lip[0, 1]) * mm)
    for x, y in lip[1:]:
        p_lip.lineTo(ox + float(x) * mm, oy + float(y) * mm)
    c.drawPath(p_lip, stroke=1, fill=0)
    c.restoreState()

    # Clean Tuck-Margin callout in open white space ABOVE the center V-notch!
    mid_lip_v = float(lip[len(lip) // 2, 1])
    lbl_y = oy + (mid_lip_v + 68.0) * mm
    c.setFillColorRGB(0.0, 0.32, 0.80)
    c.setFont("Helvetica-Bold", 8.0)
    c.drawCentredString(ox, lbl_y + 3.8 * mm, "4.4 mm TUCK MARGIN (Between solid black cut line & dashed blue line)")
    c.setFont("Helvetica", 7.5)
    c.drawCentredString(ox, lbl_y, "Slides UP behind the 3D-printed Silver V-Crest Lip!")
    c.saveState()
    c.setStrokeColorRGB(0.0, 0.35, 0.85)
    c.setLineWidth(0.75)
    idx_ptr = int(len(lip) * 0.36)
    c.line(ox - 8 * mm, lbl_y - 1.5 * mm, ox + float(lip[idx_ptr, 0]) * mm, oy + (float(lip[idx_ptr, 1]) + 2.2) * mm)
    c.restoreState()

    c.saveState()
    c.setStrokeColorRGB(0.45, 0.45, 0.45)
    c.setLineWidth(0.6)
    c.setDash(4, 3)
    p_ns = c.beginPath()
    p_ns.moveTo(ox + float(nose[0, 0]) * mm, oy + float(nose[0, 1]) * mm)
    for x, y in nose[1:]:
        p_ns.lineTo(ox + float(x) * mm, oy + float(y) * mm)
    c.drawPath(p_ns, stroke=1, fill=0)
    c.restoreState()

    c.saveState()
    c.setStrokeColorRGB(0.0, 0.0, 0.0)
    c.setLineWidth(1.4)
    p_cut = c.beginPath()
    p_cut.moveTo(ox + float(outer[0, 0]) * mm, oy + float(outer[0, 1]) * mm)
    for x, y in outer[1:]:
        p_cut.lineTo(ox + float(x) * mm, oy + float(y) * mm)
    p_cut.close()
    c.drawPath(p_cut, stroke=1, fill=0)
    c.restoreState()

    c.setStrokeColorRGB(0.0, 0.0, 0.0)
    c.setFillColorRGB(0.0, 0.0, 0.0)
    c.setLineWidth(1.1)

    rx0 = 18.0 * mm
    ry0 = 14.0 * mm
    c.line(rx0, ry0, rx0 + 100.0 * mm, ry0)
    for m_i in range(0, 101, 10):
        th = 3.2 * mm if m_i % 50 == 0 else 1.8 * mm
        c.line(rx0 + m_i * mm, ry0 - th, rx0 + m_i * mm, ry0 + th)
        c.setFont("Helvetica", 6.5)
        c.drawCentredString(rx0 + m_i * mm, ry0 + 3.8 * mm, f"{m_i}")
    c.setFont("Helvetica-Bold", 8.0)
    c.drawString(rx0, ry0 - 6.5 * mm, "EXACT 100.0 mm METRIC CALIBRATION RULER")

    ix0 = page_w - 18.0 * mm - 4.0 * inch
    c.line(ix0, ry0, ix0 + 4.0 * inch, ry0)
    for q_i in range(0, 17):
        th = 3.2 * mm if q_i % 4 == 0 else (2.2 * mm if q_i % 2 == 0 else 1.3 * mm)
        c.line(ix0 + 0.25 * q_i * inch, ry0 - th, ix0 + 0.25 * q_i * inch, ry0 + th)
        if q_i % 4 == 0:
            c.setFont("Helvetica", 6.5)
            c.drawCentredString(ix0 + 0.25 * q_i * inch, ry0 + 3.8 * mm, f'{q_i // 4}"')
    c.setFont("Helvetica-Bold", 8.0)
    c.drawString(ix0, ry0 - 6.5 * mm, "EXACT 4.00 INCH IMPERIAL CALIBRATION RULER")

    vx0 = 11.0 * mm
    vy0 = 55.0 * mm
    c.line(vx0, vy0, vx0, vy0 + 100.0 * mm)
    for m_i in range(0, 101, 10):
        th = 2.8 * mm if m_i % 50 == 0 else 1.6 * mm
        c.line(vx0 - th, vy0 + m_i * mm, vx0 + th, vy0 + m_i * mm)
    c.saveState()
    c.translate(7.5 * mm, vy0 + 50.0 * mm)
    c.rotate(90)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawCentredString(0, 0, "100.0 mm VERTICAL CHECK")
    c.restoreState()

    c.showPage()
    c.save()
    return p_pdf


def build_docx_guide_and_template(data: dict, mw_dir: Path, out_dir: Path, template_png: Path, box_w_mm: float, box_h_mm: float) -> Path:
    import docx
    from docx.enum.section import WD_ORIENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Mm, Pt, RGBColor

    doc = docx.Document()
    md = data["mask_dims_mm"]
    fs = data["flat_visor_span_mm"]

    sec1 = doc.sections[0]
    sec1.top_margin = Mm(15)
    sec1.bottom_margin = Mm(15)
    sec1.left_margin = Mm(18)
    sec1.right_margin = Mm(18)

    h1 = doc.add_heading("Dottore Cosplay Mask — Maker, Painting & Visor Assembly Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 48, 96)

    sub = doc.add_paragraph()
    r_sub = sub.add_run(
        f"Model: MW_62_Dottore_Mask (@CosplayDad3D)  •  Adult Fit: {md['outer_temple_width_mm']} × {md['height_mm']} mm "
        f"({md['clear_inner_temple_width_mm']} mm Clear Inner Temple Width)  •  Flat Visor Cut Size: {fs['width_mm']} × {fs['height_mm']} mm"
    )
    r_sub.bold = True
    r_sub.font.size = Pt(10)
    r_sub.font.color.rgb = RGBColor(60, 80, 110)

    asm_img = mw_dir / "07_Real_Print_Photos" / "01_Dottore_Mask_Assembled_Visor_Concept.jpg"
    ver_img = mw_dir / "07_Real_Print_Photos" / "03_Dottore_Mask_Verify_VisorLip_And_EyeHoles.png"
    if asm_img.exists() and ver_img.exists():
        tbl = doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0 = tbl.cell(0, 0).paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.add_run().add_picture(str(asm_img), width=Mm(82))
        p1 = tbl.cell(0, 1).paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.add_run().add_picture(str(ver_img), width=Mm(82))

    doc.add_heading("1. Bill of Materials (What You Need)", level=2)
    bom_items = [
        ("3D-Printed Mask Frame (Choose ONE STL): ", "`Dottore_Mask_Visor_StrapBridges_mm.stl` (recommended — includes 2× hidden inner temple strap bridges for 3/4\" or 1\" elastic) OR `Dottore_Mask_Visor_Clean_mm.stl` (smooth inner temples if gluing on clear strap clips)."),
        ("Dark Tinted See-Through Flexible Plastic Sheet (0.4 mm – 0.8 mm thick, at least 240 × 150 mm): ", "Best inexpensive options: (1) Dark-smoke tinted PETG/polycarbonate replacement face-shield visor (~$8 on Amazon/hardware store), (2) Shade-3 tinted welding face-shield sheet, (3) 0.5 mm smoked PVC binding cover, OR (4) 0.5 mm clear PETG sheet with 15%–20% VLT automotive window-tint film applied."),
        ("3D-Printed Wig-Safe Rear Strap Clasp Kit (Included STL — Zero Sewing & Zero Extra Buckles!): ", "Print `Dottore_Mask_Wig_Strap_Clasp_Kit_3_4in_20mm.stl` (or `_1in_25mm.stl` for 1\" elastic) flat on the bed in ~8 minutes with zero supports. Includes 1× Snag-Free Flat G-Hook, 1× Self-Centering Catch Loop, and 2× Grip-Wave Temple Tri-Glides so two split side straps wrap around/under a styled cosplay wig and hook behind your head! Just add ~20 inches of plain 3/4\" or 1\" black elastic."),
        ("Adhesive & Optional Foam Pads: ", "3M VHB 4905 thin clear double-sided tape or E6000 applied ONLY on the opaque nose & temple backing (never use superglue/CA glue, as fumes fog clear/tinted visors!), plus optional 2 mm self-adhesive black EVA foam pads for the nose bridge & temples."),
    ]
    for b_lead, b_rest in bom_items:
        p = doc.add_paragraph(style="List Bullet")
        rl = p.add_run(b_lead)
        rl.bold = True
        p.add_run(b_rest)

    doc.add_heading("2. 3D Printing & Support-Free Tuck-Slot Settings", level=2)
    print_items = [
        "Layer Height & Walls: 0.16 mm layer height (0.20 mm nozzle-friendly), 3 wall loops, 15% Gyroid infill (~95g filament).",
        "Print Orientation: Stand the mask upright on the build plate tilted ~18°–22° backward.",
        "Supports: Enable Organic Tree Supports set strictly to 'On Build Plate Only'. Because the 5.2 mm deep × 1.65 mm wide V-Crest visor tuck-slot opens downward toward a 45° self-supporting roof, ZERO support trees enter the visor slot!",
        "Slicer Scaling Tip: If scaling the STL in Bambu Studio (e.g., 93% for petite/teen faces or 106% for broad XL faces), scale the SVG/DXF/PDF visor template by the exact same percentage!",
    ]
    for item in print_items:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("3. Painting Guide (Paint 100% Before Installing the Visor!)", level=2)
    paint_items = [
        "Step 1 — Sand & Prime: Lightly wet-sand the upper crest facets (220 -> 400 grit) and apply filler-primer. Keep paint thin near the lip opening so the 1.65 mm slot stays clear.",
        "Step 2 — Matte Black Base (Back & Visor Bed): Paint the entire inner face side AND the recessed front visor bed (nose spine, orbital struts, and outer temple backing) matte black so nothing bright shows behind the smoked plastic.",
        "Step 3 — Pale Ice-Silver V-Crest & Lip: Paint the raised V-crest shield and upward horns metallic ice-silver / pale cryo-blue, with crisp black panel-line wash in the zigzag grooves.",
        "Step 4 — Metallic Gold Crown & Cobalt Blue Accents: Paint the upper diamond-arch crown metallic gold, and paint BOTH the central 4-point star AND the exposed 3.2 mm lower curved cheek-arch trim metallic cobalt/cryo blue!",
    ]
    for item in paint_items:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("4. Cutting & Installing the Tinted Black Visor Sheet", level=2)
    asm_steps = [
        f"Laser Cutting (.svg / .dxf): Load `Dottore_Mask_Visor_LaserCut_CutOnly_1to1.svg` or `Dottore_Mask_Visor_LaserCut_1to1.dxf` in LightBurn, xTool, Glowforge, or Cricut. Confirm bounding dimensions read {fs['width_mm']} × {fs['height_mm']} mm. (Note: Never laser-cut PVC/vinyl — use PETG, polycarbonate, or acrylic film for laser cutting; cut PVC by hand with scissors!)",
        "Hand Tracing & Scissors Cutting: Print the last page of this Word doc (or Page 2 of `Dottore_Mask_Visor_Template_And_Guide_1to1.pdf`) at '100% Actual Size'. Check the 100.0 mm & 1.00 inch rulers first! Tape the paper cutout over your protective-filmed dark plastic sheet and cut smoothly along the solid black outer line using sharp curved Lexan scissors or a fresh craft blade. DO NOT cut out the eye holes!",
        "Tuck & Seat Into Lip: Peel protective film from both sides of the visor. Gently flex the visor across the central nose line (optional: warm the center nose ridge with a hairdryer on LOW for 5 seconds so it holds a gentle curve). Slide the upper 4.4 mm V-edge UP into the 5.2 mm undercut lip behind the silver V-crest until fully seated!",
        "Invisible Visor Securing: Check from the front that the curved lower edges of the black visor rest cleanly right above the 3.2 mm metallic-blue cheek trim. Place small strips of 3M VHB 4905 tape (or tiny dots of E6000 — never superglue!) on the solid black nose spine and outer temple wings behind the visor (>6 mm away from the eye holes) and press flush.",
        "No-Sew Wig-Safe Split Strap Rigging: Cut TWO 10–11 inch (250–280 mm) strips of elastic. On each side of the mask, pass one end through a printed Temple Tri-Glide Slider, loop it through the mask's Hidden Inner Temple Bridge, and feed the tail back over the center grip bar of the Tri-Glide (zero sewing!). Thread the rear end of the Left Strap through the Dual-Slot Male G-Hook Clasp, and the rear end of the Right Strap through the Dual-Slot Female Catch Clasp. Hold the mask to your face, pass both straps under the back of your styled wig, and slide the G-Hook down over the Catch Post until it clicks!",
    ]
    for item in asm_steps:
        doc.add_paragraph(item, style="List Number")

    sec2 = doc.add_section(docx.enum.section.WD_SECTION.NEW_PAGE)
    sec2.orientation = WD_ORIENT.LANDSCAPE
    sec2.page_width = Mm(279.4)
    sec2.page_height = Mm(215.9)
    sec2.top_margin = Mm(12)
    sec2.bottom_margin = Mm(12)
    sec2.left_margin = Mm(14)
    sec2.right_margin = Mm(14)

    p_tmpl = doc.add_paragraph()
    p_tmpl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tmpl.paragraph_format.space_before = Pt(0)
    p_tmpl.paragraph_format.space_after = Pt(0)
    p_tmpl.add_run().add_picture(str(template_png), width=Mm(box_w_mm), height=Mm(box_h_mm))

    p_docx = out_dir / "Dottore_Mask_Assembly_And_1to1_Template.docx"
    doc.save(str(p_docx))
    return p_docx


def build_markdown_instructions(data: dict, out_dir: Path) -> Path:
    md = data["mask_dims_mm"]
    fs = data["flat_visor_span_mm"]
    txt = f"""# Dottore Cosplay Mask (`MW_62_Dottore_Mask`) — Maker & Visor Assembly Guide

## Included Files Overview
- **`05_Final_STL_Under500k/`**
  - `Dottore_Mask_Visor_StrapBridges_mm.stl` — **Recommended**: True wearable adult mask frame (`{md['outer_temple_width_mm']} × {md['height_mm']} mm`, `{md['clear_inner_temple_width_mm']} mm` clear inner temple width) featuring the **`{md['tuck_slot_depth_mm']} × {md['tuck_slot_gap_mm']} mm` Undercut V-Crest Visor Tuck-Lip**, **Angled Cosplay Eye Holes**, **3.2 mm Metallic-Blue Lower Cheek Trim Ledge**, and **2× Hidden Inner Temple Strap Bridges**.
  - `Dottore_Mask_Visor_Clean_mm.stl` — Identical visor-lip & eye-hole mask frame with smooth inner temples (for glue-on strap clips).
  - `Dottore_Mask_v1.stl` — Original solid sculptural mesh (locked reference).
- **`08_Visor_LaserCut_And_Templates/`**
  - `Dottore_Mask_Visor_LaserCut_CutOnly_1to1.svg` — Pure single-path `1:1` laser/plotter cut vector (`{fs['width_mm']} × {fs['height_mm']} mm`).
  - `Dottore_Mask_Visor_LaserCut_WithGuides_1to1.svg` — `1:1` SVG with separate `#FF0000` cut layer + `#0055FF` lip-tuck & eye alignment guides + `100.0 mm` scale bar.
  - `Dottore_Mask_Visor_LaserCut_1to1.dxf` — Metric (`mm`) CAD DXF with `CUT_OUTER` and `REF_GUIDES_DO_NOT_CUT` layers.
  - `Dottore_Mask_Visor_Template_And_Guide_1to1.pdf` — Illustrated Maker Guide + **Page 2 Vector `1:1` Actual-Size Printable Cut Template** (with `100.0 mm` & `4.00 inch` calibration rulers).
  - `Dottore_Mask_Assembly_And_1to1_Template.docx` — Editable Microsoft Word Maker Guide + **Landscape `1:1` Printable Cut Template**.

---

## Bill of Materials
1. **Tinted See-Through Flexible Plastic Sheet (`0.4 mm – 0.8 mm` thick, min `240 × 150 mm`)**:
   - Dark smoke-tinted PETG or polycarbonate safety face-shield replacement visor (~$8), Shade-3 welding face shield, `0.5 mm` smoked PVC report cover *(hand-cut only — never laser-cut PVC!)*, or `0.5 mm` clear PETG laminated with 15%–20% VLT automotive window-tint film.
2. **Elastic Strap**: `3/4-inch` (`20 mm`) or `1-inch` (`25 mm`) black or clear elastic band + tri-glide slider.
3. **Adhesive & Comfort Liner**: Thin double-sided clear VHB craft tape or tiny dots of clear E6000 (used only on the opaque nose spine & outer temple wings), plus optional `2–3 mm` EVA foam nose/temple pads.

---

## Step-by-Step Build & Assembly
1. **3D Print (`Support-Free Visor Slot`)**: Print upright tilted `~18°–22°` backward at `0.16 mm` layer height, 3 walls, 15% Gyroid infill, with **Organic Tree Supports (On Build Plate Only)**. No supports enter the downward-opening V-crest tuck-slot!
2. **Paint Before Installing the Visor**:
   - Paint the interior and recessed front visor bed **Matte Black**.
   - Paint the V-crest shield & lip **Pale Metallic Ice-Blue / Silver**, the top arch crown **Metallic Gold**, and both the center 4-point star and the exposed `3.2 mm` lower curved cheek-arch rim **Metallic Cobalt / Cryo Blue**.
3. **Cut the Tinted Black Visor (`{fs['width_mm']} × {fs['height_mm']} mm`)**:
   - **Laser / Plotter**: Cut `Dottore_Mask_Visor_LaserCut_CutOnly_1to1.svg` or `.dxf` at `100%` (`1:1` mm).
   - **Scissors / Knife**: Print Page 2 of the PDF (or final page of the `.docx`) at **`100% / Actual Size`**, verify the `100.0 mm` ruler with a real ruler, tape onto your protective-filmed dark plastic sheet, and cut cleanly along the solid black outer line. **Do NOT cut out the eye windows!**
4. **Tuck Into the V-Crest Lip & Secure**:
   - Peel protective film, gently curve the sheet across the center nose line, and slide the top `4.4 mm` V-edge **up behind the overhanging Silver V-Crest Lip** until fully seated.
   - Verify the curved lower visor arches sit right above the `3.2 mm` metallic-blue cheek trim. Adhere the center nose spine and outer temple wings from behind using thin VHB tape or tiny dots of E6000 (keep adhesive `>6 mm` away from the eye openings), then thread your elastic strap through the hidden inner temple bridges!
"""
    p_md = out_dir / "MAKER_INSTRUCTIONS.md"
    p_md.write_text(txt, encoding="utf-8")
    return p_md


def main() -> None:
    mw_dir = Path(r"G:\My Drive\!cosplaydad3d\04_MakerWorld_Models\MW_62_Dottore_Mask")
    visor_json = mw_dir / "04_Blender_Working" / "visor_2d_1to1.json"
    out_dir = mw_dir / "08_Visor_LaserCut_And_Templates"
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_data = json.loads(visor_json.read_text(encoding="utf-8"))
    data = canonicalize_and_symmetrize_visor(raw_data)

    p_svg1, p_svg2 = build_svg_files(data, out_dir)
    p_dxf = build_dxf_file(data, out_dir)

    tmp_png = mw_dir / "04_Blender_Working" / "_template_1to1_300dpi.png"
    bw_mm, bh_mm = render_high_dpi_1to1_template_png(data, tmp_png, dpi=300)

    p_pdf = build_pdf_guide_and_1to1_template(data, mw_dir, out_dir)
    p_docx = build_docx_guide_and_template(data, mw_dir, out_dir, tmp_png, bw_mm, bh_mm)
    p_md = build_markdown_instructions(data, out_dir)

    prev_png = mw_dir / "07_Real_Print_Photos" / "04_Dottore_Mask_1to1_Visor_Template_Preview.png"
    copy2(tmp_png, prev_png)

    print("Generated symmetric 1:1 Visor Laser-Cut & Printable Template deliverables:")
    for p in (p_svg1, p_svg2, p_dxf, p_pdf, p_docx, p_md, prev_png):
        print(f"  - {p.name} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
