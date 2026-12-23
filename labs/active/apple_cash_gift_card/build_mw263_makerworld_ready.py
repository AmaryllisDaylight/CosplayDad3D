#!/usr/bin/env python3
"""
MW_263 — Customizable Digital Cash & Holiday Gift Card (`makerworld_ready` Stage-1 Builder)
===========================================================================================
Stages the complete Three-Folder @CosplayDad3D distribution package under:
  G:/My Drive/!cosplaydad3d/04_MakerWorld_Models/MW_263_Customizable_Digital_Cash_Gift_Card/
    - 05_Final_STL_Under500k/        (16 watertight per-color STLs)
    - 06_Bambu_3MF_Profile/          (5-Plate 4-Color AMS .3mf + 3D Plate Audit sheet)
    - 07_Real_Print_Photos/          (Ready for Stage-2 real camera photos + CAD_Renders/)
    - 08_Build_Guide/                (Editable .docx + .pdf Beginner Print & Customizer Guide)
    - MakerWorld_Ready/              (00_UPLOAD_ANSWERS.docx, .3mf, .scad, 06_-09_ 4:3 CAD slides, 10_DOC_*.pdf;
                                      Slots 01_-05_ strictly held open for Stage-2 real print photos!)
    - Instagram_Ready/               (00_INSTAGRAM_*.docx + 02_-05_ native 1440x1920 3:4 slides; Slot 01 held open)
    - Facebook_And_Community_Ready/  (Generated via scripts/build_facebook_community_ready.py in Stage-1 mode)
    - MODEL_LISTING.md               (1:1 reality-synced listing markdown)
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Sequence, Tuple

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.publishing.ip_and_seo import assert_ip_safe

# ---------------------------------------------------------------------------
# Canonical Metadata (Synced 1:1 with real saved 5-Plate .3mf!)
# ---------------------------------------------------------------------------
MODEL_FOLDER = "MW_263_Customizable_Digital_Cash_Gift_Card"
CATEGORY_LIVE = "Household > Festivities"
TAGS_10 = [
    "gift card",
    "christmas gift",
    "apple cash",
    "customizable",
    "parametric",
    "openscad",
    "multicolor",
    "ams",
    "stocking stuffer",
    "holiday gift",
]
assert len(TAGS_10) == 10 and len(set(t.lower() for t in TAGS_10)) == 10

TITLES = [
    "Customizable Digital Cash Gift Card (4-Color AMS)",  # 49/50
    "Custom Apple Cash & Gift Card Maker (AMS + SCAD)",   # 48/50
    "Write-In Holiday Cash Gift Card + Customizer",       # 44/50
]
for _t in TITLES:
    assert len(_t) <= 50, f"Title exceeds 50 chars ({len(_t)}): {_t}"
    assert_ip_safe(_t, "Title")

PROFILE_NAME = "5-Plate Holiday Pack (4 Singles + All-4 Combo)"
assert len(PROFILE_NAME) <= 50

# Plain-English jargon blocklist (BUILD_GUIDE_WRITING_PLAYBOOK.md)
BANNED_JARGON = [
    "0.0000",
    "interference",
    "engineering manual",
    "outer race",
    "inner race",
    "thrust shoulder",
    "radial clearance",
    "equatorial",
    "mortise",
    "tenon",
    "septum",
    "self-supporting",
    "cantilever",
    "z-seam",
    "monolithic",
    "double-shear",
    "clevis",
    "manifold",
    "watertight",
    "arachne",
    "per-object override",
    "-y to +y",
]

# @CosplayDad3D Cover System v2.0 — `mini_utility` Emerald Green Palette
FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_ARIAL_B = r"C:\Windows\Fonts\arialbd.ttf"
FONT_ARIAL = r"C:\Windows\Fonts\arial.ttf"

BG_DARK = (11, 17, 15)          # deep slate-emerald studio backdrop
PANEL_BG = (17, 25, 22)
EMERALD = (20, 202, 118)        # #14CA76
EMERALD_TXT = (72, 236, 158)    # #48EC9E
PILL_FG = (7, 24, 15)           # #07180F
WHITE = (250, 252, 255)         # #FAFCFF
MUTED = (182, 198, 192)
RED_ACCENT = (225, 52, 68)
GOLD_ACCENT = (245, 206, 87)


def load_bahn(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_BAHN, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def make_studio_bg(w: int, h: int) -> Image.Image:
    """Rich dark slate-emerald studio canvas with subtle emerald top-right directional glow."""
    im = Image.new("RGB", (w, h), BG_DARK)
    # Soft directional glow
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(glow)
    dr.ellipse([int(w * 0.50), int(-h * 0.18), int(w * 1.15), int(h * 0.65)], fill=(20, 202, 118, 42))
    dr.ellipse([int(-w * 0.18), int(h * 0.55), int(w * 0.48), int(h * 1.18)], fill=(20, 140, 95, 28))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=int(min(w, h) * 0.08)))
    im = Image.alpha_composite(im.convert("RGBA"), glow).convert("RGB")
    return im


def draw_pill(
    dr: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    bg: Tuple[int, int, int],
    fg: Tuple[int, int, int],
    pad_x: int = 34,
    pad_y: int = 14,
    outline: Tuple[int, int, int] | None = None,
    outline_w: int = 3,
) -> Tuple[int, int, int, int]:
    bbox = dr.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    bw, bh = tw + 2 * pad_x, th + 2 * pad_y
    x0, y0 = int(cx - bw // 2), int(cy - bh // 2)
    x1, y1 = x0 + bw, y0 + bh
    dr.rounded_rectangle([x0, y0, x1, y1], radius=bh // 2, fill=bg, outline=outline, width=outline_w if outline else 0)
    dr.text((cx - tw // 2 - bbox[0], cy - th // 2 - bbox[1]), text, font=font, fill=fg)
    return (x0, y0, x1, y1)


def draw_cad_badge(dr: ImageDraw.ImageDraw, w: int, h: int, label: str = "3D CAD RENDER") -> None:
    """Explicit CAD render transparency badge in bottom-right safe margin."""
    f = load_bahn(max(24, int(w * 0.013)), 700, 90)
    bbox = dr.textbbox((0, 0), label, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    px, py = 20, 10
    x1 = w - int(w * 0.035)
    y1 = h - int(h * 0.032)
    x0 = x1 - tw - 2 * px
    y0 = y1 - th - 2 * py
    dr.rounded_rectangle([x0, y0, x1, y1], radius=(y1 - y0) // 2, fill=(13, 18, 22), outline=EMERALD, width=3)
    dr.text((x0 + px - bbox[0], y0 + py - bbox[1]), label, font=f, fill=EMERALD_TXT)


def paste_rounded_card_img(
    canvas: Image.Image,
    src_path: Path,
    box: Tuple[int, int, int, int],
    crop_margins: Tuple[float, float, float, float] = (0.04, 0.04, 0.04, 0.04),
    corner_r: int = 24,
    border_col: Tuple[int, int, int] = (46, 62, 56),
) -> None:
    im = Image.open(src_path).convert("RGB")
    iw, ih = im.size
    im = im.crop((
        int(iw * crop_margins[0]),
        int(ih * crop_margins[1]),
        int(iw * (1.0 - crop_margins[2])),
        int(ih * (1.0 - crop_margins[3])),
    ))
    bw, bh = box[2] - box[0], box[3] - box[1]
    im.thumbnail((bw, bh), Image.Resampling.LANCZOS)
    tw, th = im.size
    ox = box[0] + (bw - tw) // 2
    oy = box[1] + (bh - th) // 2

    # Subtle drop shadow
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sdr = ImageDraw.Draw(sh)
    sdr.rounded_rectangle([ox + 8, oy + 12, ox + tw + 8, oy + th + 12], radius=corner_r, fill=(0, 0, 0, 140))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=16))
    canvas.paste(Image.alpha_composite(canvas.convert("RGBA"), sh).convert("RGB"))

    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw - 1, th - 1], radius=corner_r, fill=255)
    canvas.paste(im, (ox, oy), mask)
    ImageDraw.Draw(canvas).rounded_rectangle([ox, oy, ox + tw, oy + th], radius=corner_r, outline=border_col, width=3)


def paste_card_cutout(
    canvas: Image.Image,
    src_path: Path,
    target_cx: int,
    target_cy: int,
    target_w: int,
    bg_thresh: int = 225,
) -> Tuple[int, int, int, int]:
    """Extracts the crisp matte-black card from the light grey Blender studio render with clean anti-aliased edges."""
    import numpy as np
    im = Image.open(src_path).convert("RGB")
    arr = np.array(im)
    # Studio background is uniform light grey (~236,236,236); card exterior edge is matte black (~60,62,65)
    is_bg = (arr[:, :, 0] > bg_thresh) & (arr[:, :, 1] > bg_thresh) & (arr[:, :, 2] > bg_thresh)
    from scipy import ndimage
    # Flood-fill background from corners so interior white letters stay 100% solid!
    lbl, _ = ndimage.label(is_bg)
    corner_lbls = {lbl[0, 0], lbl[0, -1], lbl[-1, 0], lbl[-1, -1]} - {0}
    outer_bg = np.isin(lbl, list(corner_lbls))
    fg = ~outer_bg
    ys, xs = np.where(fg)
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    crop_rgb = im.crop((x0, y0, x1 + 1, y1 + 1))
    crop_alpha = Image.fromarray((fg[y0 : y1 + 1, x0 : x1 + 1].astype(np.uint8) * 255))
    # Gentle 1px smooth alpha edge
    crop_alpha = crop_alpha.filter(ImageFilter.GaussianBlur(radius=0.8))

    cw, ch = crop_rgb.size
    sc = target_w / cw
    nw, nh = int(round(cw * sc)), int(round(ch * sc))
    crop_rgb = crop_rgb.resize((nw, nh), Image.Resampling.LANCZOS)
    crop_alpha = crop_alpha.resize((nw, nh), Image.Resampling.LANCZOS)

    ox, oy = target_cx - nw // 2, target_cy - nh // 2
    # Shadow
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sh_alpha = crop_alpha.point(lambda p: int(p * 0.55))
    sh.paste(Image.new("RGBA", (nw, nh), (0, 0, 0, 255)), (ox + 12, oy + 18), sh_alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=18))
    merged = Image.alpha_composite(canvas.convert("RGBA"), sh)
    merged.paste(crop_rgb, (ox, oy), crop_alpha)
    canvas.paste(merged.convert("RGB"))
    return (ox, oy, ox + nw, oy + nh)


# ---------------------------------------------------------------------------
# Gallery Slides (2400x1800 4:3 for MakerWorld_Ready/)
# ---------------------------------------------------------------------------
def build_mw_gallery_slides(lab_dir: Path, mwr_dir: Path) -> List[Path]:
    out_files: List[Path] = []

    # SLIDE 06: All 4 Holiday Card Variants (4:3, 2400x1800)
    W, H = 2400, 1800
    im6 = make_studio_bg(W, H)
    dr = ImageDraw.Draw(im6)
    draw_pill(dr, W // 2, 112, "4 READY-TO-PRINT HOLIDAY CARDS + CUSTOMIZER", load_bahn(42, 700, 88), EMERALD, PILL_FG, 38, 14)
    f_title = load_bahn(116, 700, 82)
    t_str = "DIGITAL CASH GIFT CARD PACK"
    tb = dr.textbbox((0, 0), t_str, font=f_title)
    dr.text(((W - (tb[2] - tb[0])) // 2, 178), t_str, font=f_title, fill=WHITE)
    f_sub = load_bahn(46, 600, 90)
    s_str = "WRITE ANY NAME WITH A REGULAR SHARPIE  •  NO SUPPORTS  •  ONLY 11 COLOR SWAPS"
    sb = dr.textbbox((0, 0), s_str, font=f_sub)
    dr.text(((W - (sb[2] - sb[0])) // 2, 314), s_str, font=f_sub, fill=EMERALD_TXT)

    card_specs = [
        ("02_Hero_3D_Mom_And_Dad.jpg", "PLATE 1 • FROM: MOM & DAD", 630, 680),
        ("02_Hero_3D_Dad.jpg", "PLATE 2 • FROM: DAD", 1770, 680),
        ("02_Hero_3D_Mom.jpg", "PLATE 3 • FROM: MOM", 630, 1320),
        ("02_Hero_3D_Blank_To_From.jpg", "PLATE 4 • DOUBLE BLANK WRITE-IN", 1770, 1320),
    ]
    f_cap = load_bahn(34, 700, 88)
    for fn, cap, cx, cy in card_specs:
        box = paste_card_cutout(im6, lab_dir / fn, cx, cy, target_w=820)
        draw_pill(dr, cx, box[3] + 46, cap, f_cap, PANEL_BG, WHITE, 26, 10, outline=EMERALD, outline_w=3)
    draw_cad_badge(dr, W, H, "3D CAD RENDER")
    p6 = mwr_dir / "06_Gallery_1_All_4_Cards_CAD_4x3.jpg"
    im6.save(p6, quality=95)
    out_files.append(p6)

    # SLIDE 07: Radial Non-Crossing Feature Callout Diagram (4:3, 2400x1800)
    im7 = make_studio_bg(W, H)
    dr = ImageDraw.Draw(im7)
    draw_pill(dr, W // 2, 108, "SMART 4-COLOR AMS DESIGN", load_bahn(40, 700, 88), EMERALD, PILL_FG, 36, 14)
    t7 = "BUILT TO PRINT FAST & CLEAN"
    tb7 = dr.textbbox((0, 0), t7, font=f_title)
    dr.text(((W - (tb7[2] - tb7[0])) // 2, 174), t7, font=f_title, fill=WHITE)

    # Centered hero card (leaves generous margins all around for non-crossing radial callouts!)
    cbox = paste_card_cutout(im7, lab_dir / "02_Hero_3D_Mom_And_Dad.jpg", W // 2, 990, target_w=1140)
    cx0, cy0, cx1, cy1 = cbox
    cw, ch = cx1 - cx0, cy1 - cy0

    # Define 6 radial callouts: (target_xy, elbow_xy, pill_center_xy, title, sub)
    callouts = [
        # Top-Left
        ((cx0 + int(cw * 0.14), cy0 + int(ch * 0.18)), (cx0 - 65, 510), (315, 510), "CRISP TEXT & LOGOS", "Prints face-down on PEI"),
        # Mid-Left
        ((cx0 + int(cw * 0.28), cy0 + int(ch * 0.45)), (cx0 - 80, 950), (305, 950), "HIDDEN WHITE BACKING", "Bright colors over black"),
        # Bottom-Left (routes cleanly to the left end of the white strip — zero crossing over "From:"!)
        ((cx0 + int(cw * 0.24), cy0 + int(ch * 0.72)), (cx0 - 70, 1440), (325, 1440), "SHARPIE WRITE-IN STRIP", "Flush matte white surface"),
        # Top-Right
        ((cx0 + int(cw * 0.85), cy0 + int(ch * 0.18)), (cx1 + 65, 510), (2085, 510), "7 BRANDS & 7 OCCASIONS", "OpenSCAD Customizer"),
        # Mid-Right
        ((cx0 + int(cw * 0.84), cy0 + int(ch * 0.48)), (cx1 + 80, 950), (2095, 950), "ONLY 11 COLOR SWAPS", "Low waste • 1h per card"),
        # Bottom-Right (routes cleanly to the bottom-right outer edge — zero crossing over text!)
        ((cx0 + int(cw * 0.84), cy0 + int(ch * 0.94)), (cx1 + 65, 1440), (2075, 1440), "ZERO SUPPORTS OR BRIM", "Solid 2.4 mm card feel"),
    ]

    # PASS 1: Draw ALL leader lines + bullseye target dots FIRST (zero line-over-pill!)
    for (tx, ty), (ex, ey), (px, py), _, _ in callouts:
        dr.line([(tx, ty), (ex, ey), (px, py)], fill=EMERALD, width=5)
        dr.ellipse([tx - 13, ty - 13, tx + 13, ty + 13], fill=EMERALD, outline=WHITE, width=3)

    # PASS 2: Draw ALL dark-glass rounded callout pills SECOND!
    f_ct = load_bahn(38, 700, 86)
    f_cs = load_bahn(29, 500, 92)
    for _, _, (px, py), ct, cs in callouts:
        pw, ph = 520, 134
        bx0, by0 = px - pw // 2, py - ph // 2
        dr.rounded_rectangle([bx0, by0, bx0 + pw, by0 + ph], radius=24, fill=(13, 18, 22), outline=EMERALD, width=4)
        bt = dr.textbbox((0, 0), ct, font=f_ct)
        bs = dr.textbbox((0, 0), cs, font=f_cs)
        dr.text((px - (bt[2] - bt[0]) // 2, by0 + 22), ct, font=f_ct, fill=WHITE)
        dr.text((px - (bs[2] - bs[0]) // 2, by0 + 76), cs, font=f_cs, fill=EMERALD_TXT)

    draw_cad_badge(dr, W, H, "3D CAD RENDER")
    p7 = mwr_dir / "07_Gallery_2_Feature_Callouts_CAD_4x3.jpg"
    im7.save(p7, quality=95)
    out_files.append(p7)

    # SLIDE 08: OpenSCAD Customizer Showcase (7 Brands x 7 Occasions!)
    im8 = make_studio_bg(W, H)
    dr = ImageDraw.Draw(im8)
    draw_pill(dr, W // 2, 108, "MAKERWORLD CUSTOMIZER INCLUDED (.SCAD)", load_bahn(40, 700, 88), EMERALD, PILL_FG, 36, 14)
    t8 = "CUSTOMIZE IN 10 SECONDS"
    tb8 = dr.textbbox((0, 0), t8, font=f_title)
    dr.text(((W - (tb8[2] - tb8[0])) // 2, 174), t8, font=f_title, fill=WHITE)
    s8 = "PICK BRAND  •  PICK HOLIDAY OR BIRTHDAY  •  SET ANY AMOUNT  •  TYPE NAMES OR LEAVE BLANK"
    sb8 = dr.textbbox((0, 0), s8, font=f_sub)
    dr.text(((W - (sb8[2] - sb8[0])) // 2, 310), s8, font=f_sub, fill=EMERALD_TXT)

    # Extract each of the 4 OpenSCAD customizer cards onto our dark studio backdrop (zero stark white box!)
    grid_src = Image.open(lab_dir / "04_OpenSCAD_Customizer_4Brand_ProofGrid.jpg").convert("RGB")
    gw, gh = grid_src.size
    quads = [
        (grid_src.crop((0, 0, gw // 2, gh // 2)), 640, 690, "APPLE CASH • CHRISTMAS"),
        (grid_src.crop((gw // 2, 0, gw, gh // 2)), 1760, 690, "GREENLIGHT • BIRTHDAY"),
        (grid_src.crop((0, gh // 2, gw // 2, gh)), 640, 1275, "VENMO • CONGRATS (DOUBLE BLANK)"),
        (grid_src.crop((gw // 2, gh // 2, gw, gh)), 1760, 1275, "GIFT CARD • THANK YOU"),
    ]
    import tempfile
    f_q = load_bahn(30, 700, 88)
    with tempfile.TemporaryDirectory() as td:
        for idx, (qim, qcx, qcy, qcap) in enumerate(quads):
            qp = Path(td) / f"q_{idx}.png"
            qim.save(qp)
            qb = paste_card_cutout(im8, qp, qcx, qcy, target_w=790, bg_thresh=232)
            draw_pill(dr, qcx, qb[3] + 40, qcap, f_q, PANEL_BG, WHITE, 24, 9, outline=EMERALD, outline_w=3)

    f_bp = load_bahn(34, 700, 88)
    draw_pill(dr, 540, 1660, "APPLE CASH • GREENLIGHT • CASH APP", f_bp, PANEL_BG, WHITE, 28, 12, outline=EMERALD, outline_w=3)
    draw_pill(dr, 1260, 1660, "VENMO • PAYPAL • ZELLE • GIFT CARD", f_bp, PANEL_BG, WHITE, 28, 12, outline=EMERALD, outline_w=3)
    draw_pill(dr, 1940, 1660, "CHRISTMAS • BIRTHDAY • MORE", f_bp, PANEL_BG, GOLD_ACCENT, 26, 12, outline=GOLD_ACCENT, outline_w=3)
    draw_cad_badge(dr, W, H, "OPENSCAD CUSTOMIZER PREVIEW")
    p8 = mwr_dir / "08_Gallery_3_Customizer_7Brands_CAD_4x3.jpg"
    im8.save(p8, quality=95)
    out_files.append(p8)

    # SLIDE 09: 5-Plate Bambu Studio Layout & Time Breakdown
    im9 = make_studio_bg(W, H)
    dr = ImageDraw.Draw(im9)
    draw_pill(dr, W // 2, 108, "5-PLATE READY-TO-PRINT .3MF INCLUDED", load_bahn(40, 700, 88), EMERALD, PILL_FG, 36, 14)
    t9 = "PRINT ONE OR ALL FOUR AT ONCE"
    tb9 = dr.textbbox((0, 0), t9, font=f_title)
    dr.text(((W - (tb9[2] - tb9[0])) // 2, 174), t9, font=f_title, fill=WHITE)
    s9 = "PLATES 1–4 FIT A1 MINI (180 MM)  •  PLATE 5 PRINTS ALL 4 CARDS TOGETHER WITH ONLY 11 SWAPS!"
    sb9 = dr.textbbox((0, 0), s9, font=load_bahn(42, 600, 90))
    dr.text(((W - (sb9[2] - sb9[0])) // 2, 312), s9, font=load_bahn(42, 600, 90), fill=EMERALD_TXT)

    # Draw 5 clean schematic plate cards in a sleek 2-row layout (Top: Plates 1..4; Bottom: Plate 5 Highlight!)
    f_pt = load_bahn(36, 700, 88)
    f_ps = load_bahn(30, 500, 92)
    top_plates = [
        ("PLATE 1", "From: Mom & Dad", "1h 03m • 20.7 g", "02_Hero_3D_Mom_And_Dad.jpg"),
        ("PLATE 2", "From: Dad", "1h 03m • 20.6 g", "02_Hero_3D_Dad.jpg"),
        ("PLATE 3", "From: Mom", "1h 03m • 20.8 g", "02_Hero_3D_Mom.jpg"),
        ("PLATE 4", "Double Blank", "1h 02m • 20.8 g", "02_Hero_3D_Blank_To_From.jpg"),
    ]
    pw_box, ph_box = 510, 520
    gap_x = 46
    start_x = (W - (4 * pw_box + 3 * gap_x)) // 2
    for idx, (pl_num, pl_nm, pl_stat, fn) in enumerate(top_plates):
        bx = start_x + idx * (pw_box + gap_x)
        by = 415
        dr.rounded_rectangle([bx, by, bx + pw_box, by + ph_box], radius=24, fill=PANEL_BG, outline=EMERALD, width=3)
        draw_pill(dr, bx + pw_box // 2, by + 48, pl_num, load_bahn(32, 700, 88), EMERALD, PILL_FG, 24, 8)
        paste_card_cutout(im9, lab_dir / fn, bx + pw_box // 2, by + 250, target_w=395)
        b1 = dr.textbbox((0, 0), pl_nm, font=f_pt)
        b2 = dr.textbbox((0, 0), pl_stat, font=f_ps)
        dr.text((bx + (pw_box - (b1[2] - b1[0])) // 2, by + 402), pl_nm, font=f_pt, fill=WHITE)
        dr.text((bx + (pw_box - (b2[2] - b2[0])) // 2, by + 455), pl_stat, font=f_ps, fill=EMERALD_TXT)

    # Bottom wide highlight box: PLATE 5 — ALL 4 CARDS TOGETHER!
    b5x0, b5y0, b5x1, b5y1 = start_x, 995, start_x + 4 * pw_box + 3 * gap_x, 1665
    dr.rounded_rectangle([b5x0, b5y0, b5x1, b5y1], radius=28, fill=(14, 24, 20), outline=GOLD_ACCENT, width=4)
    draw_pill(dr, b5x0 + 355, b5y0 + 78, "PLATE 5 • ALL 4 CARDS TOGETHER", load_bahn(38, 700, 88), GOLD_ACCENT, PILL_FG, 30, 12)
    f_b5_big = load_bahn(56, 700, 86)
    dr.text((b5x0 + 68, b5y0 + 150), "2h 52m  •  69.1 g PLA  •  ONLY 11 SWAPS!", font=f_b5_big, fill=WHITE)
    f_b5_body = load_bahn(36, 500, 92)
    dr.text((b5x0 + 68, b5y0 + 240), "Printing all 4 cards at once uses the exact same 11 color", font=f_b5_body, fill=MUTED)
    dr.text((b5x0 + 68, b5y0 + 292), "changes as printing 1 card — huge filament & time savings!", font=f_b5_body, fill=MUTED)
    dr.text((b5x0 + 68, b5y0 + 372), "AMS Slots:", font=load_bahn(36, 700, 88), fill=EMERALD_TXT)
    ams_swatches = [
        ("1: White", (245, 245, 247)),
        ("2: Green", (48, 209, 88)),
        ("3: Red", (217, 38, 56)),
        ("4: Black", (28, 28, 32)),
    ]
    sx = b5x0 + 68
    for lbl, col in ams_swatches:
        dr.rounded_rectangle([sx, b5y0 + 432, sx + 38, b5y0 + 470], radius=8, fill=col, outline=WHITE, width=2)
        dr.text((sx + 50, b5y0 + 432), lbl, font=load_bahn(34, 700, 88), fill=WHITE)
        sx += 235

    # Mini 2x2 visual of the 4 cards on the right side of the Plate 5 box!
    mini_cards = [
        ("02_Hero_3D_Mom_And_Dad.jpg", b5x1 - 560, b5y0 + 215),
        ("02_Hero_3D_Dad.jpg", b5x1 - 220, b5y0 + 215),
        ("02_Hero_3D_Mom.jpg", b5x1 - 560, b5y0 + 460),
        ("02_Hero_3D_Blank_To_From.jpg", b5x1 - 220, b5y0 + 460),
    ]
    for fn, mx, my in mini_cards:
        paste_card_cutout(im9, lab_dir / fn, mx, my, target_w=305)

    draw_cad_badge(dr, W, H, "3D CAD RENDER • BAMBU P2S")
    p9 = mwr_dir / "09_Gallery_4_5Plate_Bambu_Layout_CAD_4x3.jpg"
    im9.save(p9, quality=95)
    out_files.append(p9)
    return out_files


# ---------------------------------------------------------------------------
# Instagram Carousel Slides (EXACT 1440x1920 3:4 Vertical!)
# ---------------------------------------------------------------------------
def build_instagram_slides(lab_dir: Path, ig_dir: Path) -> List[Path]:
    W, H = 1440, 1920  # Exact 3:4 vertical ratio (0.7500)
    out_files: List[Path] = []
    f_t = load_bahn(98, 700, 82)
    f_s = load_bahn(42, 600, 90)
    f_p = load_bahn(38, 700, 88)

    # Slide 02: All 4 Cards Showcase (Slide 01 held open for real print hero photo!)
    im2 = make_studio_bg(W, H)
    dr = ImageDraw.Draw(im2)
    draw_pill(dr, W // 2, 130, "4 READY-TO-PRINT HOLIDAY CARDS", f_p, EMERALD, PILL_FG, 36, 14)
    for idx, line in enumerate(["GIVING DIGITAL CASH?", "MAKE IT UNWRAPPABLE."]):
        b = dr.textbbox((0, 0), line, font=f_t)
        dr.text(((W - (b[2] - b[0])) // 2, 200 + idx * 112), line, font=f_t, fill=WHITE if idx == 0 else EMERALD_TXT)
    coords = [
        ("02_Hero_3D_Mom_And_Dad.jpg", "MOM & DAD", 390, 790),
        ("02_Hero_3D_Dad.jpg", "DAD", 1050, 790),
        ("02_Hero_3D_Mom.jpg", "MOM", 390, 1360),
        ("02_Hero_3D_Blank_To_From.jpg", "DOUBLE BLANK", 1050, 1360),
    ]
    for fn, lbl, cx, cy in coords:
        bx = paste_card_cutout(im2, lab_dir / fn, cx, cy, target_w=585)
        draw_pill(dr, cx, bx[3] + 44, lbl, load_bahn(34, 700, 88), PANEL_BG, WHITE, 24, 10, outline=EMERALD, outline_w=3)
    draw_pill(dr, W // 2, 1790, "FLUSH WHITE STRIP • WRITE WITH ANY SHARPIE", load_bahn(36, 700, 88), PANEL_BG, GOLD_ACCENT, 34, 14, outline=GOLD_ACCENT, outline_w=3)
    draw_cad_badge(dr, W, H, "3D CAD RENDER")
    p2 = ig_dir / "02_IG_All_4_Cards_3x4.jpg"
    im2.save(p2, quality=95)
    out_files.append(p2)

    # Slide 03: Customizer (7 Brands x 7 Occasions!)
    im3 = make_studio_bg(W, H)
    dr = ImageDraw.Draw(im3)
    draw_pill(dr, W // 2, 130, "FREE MAKERWORLD CUSTOMIZER", f_p, EMERALD, PILL_FG, 36, 14)
    for idx, line in enumerate(["PICK YOUR BRAND,", "HOLIDAY & AMOUNT"]):
        b = dr.textbbox((0, 0), line, font=f_t)
        dr.text(((W - (b[2] - b[0])) // 2, 200 + idx * 112), line, font=f_t, fill=WHITE if idx == 0 else EMERALD_TXT)
    # Cut out all 4 OpenSCAD brand cards directly onto our sleek dark studio backdrop!
    grid_src = Image.open(lab_dir / "04_OpenSCAD_Customizer_4Brand_ProofGrid.jpg").convert("RGB")
    gw, gh = grid_src.size
    ig_quads = [
        (grid_src.crop((0, 0, gw // 2, gh // 2)), 390, 740, "APPLE CASH • XMAS"),
        (grid_src.crop((gw // 2, 0, gw, gh // 2)), 1050, 740, "GREENLIGHT • BDAY"),
        (grid_src.crop((0, gh // 2, gw // 2, gh)), 390, 1255, "VENMO • CONGRATS"),
        (grid_src.crop((gw // 2, gh // 2, gw, gh)), 1050, 1255, "GIFT CARD • THANKS"),
    ]
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        for idx, (qim, qcx, qcy, qcap) in enumerate(ig_quads):
            qp = Path(td) / f"igq_{idx}.png"
            qim.save(qp)
            qb = paste_card_cutout(im3, qp, qcx, qcy, target_w=585, bg_thresh=232)
            draw_pill(dr, qcx, qb[3] + 42, qcap, load_bahn(30, 700, 88), PANEL_BG, WHITE, 22, 9, outline=EMERALD, outline_w=3)
    draw_pill(dr, W // 2, 1600, "APPLE CASH • GREENLIGHT • CASH APP • VENMO", load_bahn(34, 700, 88), PANEL_BG, WHITE, 28, 12, outline=EMERALD, outline_w=3)
    draw_pill(dr, W // 2, 1710, "PAYPAL • ZELLE • CHRISTMAS • BIRTHDAY • MORE", load_bahn(34, 700, 88), PANEL_BG, EMERALD_TXT, 28, 12, outline=EMERALD, outline_w=3)
    draw_cad_badge(dr, W, H, "OPENSCAD PREVIEW")
    p3 = ig_dir / "03_IG_Customizer_7Brands_3x4.jpg"
    im3.save(p3, quality=95)
    out_files.append(p3)

    # Slide 04: Print Specs & Fast 11-Swap Efficiency
    im4 = make_studio_bg(W, H)
    dr = ImageDraw.Draw(im4)
    draw_pill(dr, W // 2, 130, "FAST AMS MULTICOLOR PRINT", f_p, EMERALD, PILL_FG, 36, 14)
    for idx, line in enumerate(["ONLY 11 SWAPS.", "ZERO SUPPORTS."]):
        b = dr.textbbox((0, 0), line, font=f_t)
        dr.text(((W - (b[2] - b[0])) // 2, 200 + idx * 112), line, font=f_t, fill=WHITE if idx == 0 else EMERALD_TXT)
    paste_card_cutout(im4, lab_dir / "02_Hero_3D_Mom_And_Dad.jpg", W // 2, 790, target_w=1080)
    rows = [
        ("1 CARD (PLATES 1–4)", "1h 02m  •  21 g PLA  •  Fits A1 Mini"),
        ("ALL 4 CARDS (PLATE 5)", "2h 52m  •  69 g PLA  •  Still only 11 swaps!"),
        ("SHARPIE WRITE-IN STRIP", "4 solid white layers — zero black bleed-through"),
        ("SOLID 2.4 MM FEEL", "No supports, no brim, smooth PEI front face"),
    ]
    y = 1190
    for head, body in rows:
        dr.rounded_rectangle([100, y, 1340, y + 132], radius=24, fill=PANEL_BG, outline=EMERALD, width=3)
        dr.text((144, y + 18), head, font=load_bahn(38, 700, 88), fill=EMERALD_TXT)
        dr.text((144, y + 70), body, font=load_bahn(34, 500, 92), fill=WHITE)
        y += 156
    draw_cad_badge(dr, W, H, "3D CAD RENDER")
    p4 = ig_dir / "04_IG_Sharpie_And_11Swaps_3x4.jpg"
    im4.save(p4, quality=95)
    out_files.append(p4)

    # Slide 05: @CosplayDad3D MakerWorld CTA End-Card
    im5 = make_studio_bg(W, H)
    dr = ImageDraw.Draw(im5)
    draw_pill(dr, W // 2, 160, "FREE ON MAKERWORLD", load_bahn(44, 700, 88), EMERALD, PILL_FG, 44, 16)
    for idx, line in enumerate(["PRINT YOUR", "CUSTOM GIFT", "CARDS TONIGHT!"]):
        b = dr.textbbox((0, 0), line, font=load_bahn(118, 700, 82))
        dr.text(((W - (b[2] - b[0])) // 2, 270 + idx * 128), line, font=load_bahn(118, 700, 82), fill=WHITE if idx < 2 else EMERALD_TXT)
    paste_card_cutout(im5, lab_dir / "02_Hero_3D_Blank_To_From.jpg", W // 2, 990, target_w=960)
    draw_pill(dr, W // 2, 1410, 'COMMENT "GIFTCARD" FOR THE LINK', load_bahn(46, 700, 88), GOLD_ACCENT, PILL_FG, 42, 18)
    b_sub = dr.textbbox((0, 0), "OR TAP THE LINK IN BIO -> @COSPLAYDAD3D", font=load_bahn(42, 700, 90))
    dr.text(((W - (b_sub[2] - b_sub[0])) // 2, 1525), "OR TAP THE LINK IN BIO -> @COSPLAYDAD3D", font=load_bahn(42, 700, 90), fill=WHITE)
    b_sub2 = dr.textbbox((0, 0), "5-Plate .3MF + Customizable OpenSCAD File Included", font=load_bahn(36, 500, 92))
    dr.text(((W - (b_sub2[2] - b_sub2[0])) // 2, 1605), "5-Plate .3MF + Customizable OpenSCAD File Included", font=load_bahn(36, 500, 92), fill=EMERALD_TXT)
    draw_cad_badge(dr, W, H, "3D CAD RENDER")
    p5 = ig_dir / "05_IG_MakerWorld_CTA_EndCard_3x4.jpg"
    im5.save(p5, quality=95)
    out_files.append(p5)
    return out_files


# ---------------------------------------------------------------------------
# Word Styling Helpers
# ---------------------------------------------------------------------------
def _set_cell_bg(cell, hex_col: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_col.lstrip("#"))
    tcPr.append(shd)


def _add_styled_table(doc: docx.Document, headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        _set_cell_bg(cell, "14382A")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)
        r.font.size = Pt(10)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx + 1].cells[c_idx]
            if r_idx % 2 == 1:
                _set_cell_bg(cell, "F3F7F5")
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(10)


def check_no_jargon(text: str, label: str) -> None:
    low = text.lower()
    hits = [j for j in BANNED_JARGON if j in low]
    if hits:
        raise ValueError(f"Banned CAD jargon found in {label}: {hits}")


# ---------------------------------------------------------------------------
# Beginner-Friendly PDF + DOCX Quick Print & Customizer Guide
# ---------------------------------------------------------------------------
def build_beginner_guide_pdf_and_docx(lab_dir: Path, guide_dir: Path, mwr_dir: Path) -> Tuple[Path, Path]:
    docx_out = guide_dir / "How_To_Print_And_Customize_Digital_Gift_Card.docx"
    pdf_out = guide_dir / "10_DOC_Quick_Print_And_Customizer_Guide.pdf"
    mwr_pdf = mwr_dir / "10_DOC_Quick_Print_And_Customizer_Guide.pdf"

    # Build clean editable DOCX first
    doc = docx.Document()
    h = doc.add_heading("How to Print & Customize: Digital Cash Gift Card", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph("@CosplayDad3D Easy Step-by-Step Print & Customizer Guide")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].italic = True

    doc.add_paragraph(
        "Giving Apple Cash, Greenlight, Venmo, or another digital gift this year? "
        "This crisp 4-color 3D-printed card turns a digital transfer into a real gift they can unwrap — "
        "complete with a smooth white write-in strip so you can fill in their name with a regular black Sharpie!"
    )

    doc.add_heading("1. Before You Print (3 Quick Tips)", level=1)
    for b_bold, b_rest in [
        ("Prints completely flat — no supports, no brim: ", "Everything is already set up inside the 5-plate print file. Just load 4 PLA colors in your AMS and hit Print."),
        ("Keep your build plate clean: ", "Wipe your Textured PEI plate with a little dish soap or rubbing alcohol first so every tiny letter sticks cleanly on Layer 1."),
        ("Use a fine-tip permanent marker: ", "A regular black Sharpie writes super cleanly on the flush white strip after the card cools off the bed."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        r1 = p.add_run(b_bold)
        r1.bold = True
        p.add_run(b_rest)

    doc.add_heading("2. AMS Filament Slots (Bambu PLA Basic)", level=1)
    _add_styled_table(
        doc,
        ["AMS Slot", "Color", "What It Prints"],
        [
            ["Slot 1", "Crisp White PLA", "Text, icons, write-in strip, and the bright backing layer behind the colors"],
            ["Slot 2", "Apple Cash Green PLA", "Border frame, $ symbol, contactless waves, holly leaves & accent arcs"],
            ["Slot 3", "Holiday Red PLA", "Merry Christmas banner pill, holly berries, sparkle & heart"],
            ["Slot 4", "Matte Black PLA", "Main card face, solid side edge, and smooth beveled back"],
        ],
    )

    doc.add_heading("3. Pick Your Plate (5-Plate .3MF File)", level=1)
    _add_styled_table(
        doc,
        ["Plate", "What's On It", "Print Time & PLA", "Color Swaps"],
        [
            ["Plate 1", "1x From: Mom & Dad (blank white To: strip)", "1h 03m • 20.7 g", "11 swaps"],
            ["Plate 2", "1x From: Dad (blank white To: strip)", "1h 03m • 20.6 g", "11 swaps"],
            ["Plate 3", "1x From: Mom (blank white To: strip)", "1h 03m • 20.8 g", "11 swaps"],
            ["Plate 4", "1x Double Blank (blank To: and From: strips)", "1h 02m • 20.8 g", "11 swaps"],
            ["Plate 5", "All 4 Cards Together on one plate!", "2h 52m • 69.1 g", "11 swaps total!"],
        ],
    )

    doc.add_heading("4. Want a Different Brand, Holiday, Amount, or Name?", level=1)
    doc.add_paragraph(
        "Click the green Customize button right on the MakerWorld model page! No coding needed — just pick from 6 simple boxes:"
    )
    for b_bold, b_rest in [
        ("Card Brand: ", "Choose Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, or Gift Card (colors & logos update automatically!)."),
        ("Occasion: ", "Choose Merry Christmas, Happy Birthday, Happy Holidays, Congrats!, Thank You, Just Because, or Custom."),
        ("Amount: ", "Type any amount you want — $25, $50, $100, $200, or anything else."),
        ("To & From Names: ", "Leave either box empty to get a clean white Sharpie write-in strip, or type names to print them right into the card."),
        ("Print Face-Down Toggle: ", "Leave it unchecked while previewing so you can read the front, then check Print_Face_Down before downloading for a smooth Textured PEI finish!"),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        r1 = p.add_run(b_bold)
        r1.bold = True
        p.add_run(b_rest)

    doc.add_heading("5. Need a Hand?", level=1)
    doc.add_paragraph(
        "Have a question or want to share a photo of your finished gift cards? "
        "Drop a comment on MakerWorld or visit https://cosplaydad3d.web.app (@CosplayDad3D Builder Support) — happy printing and Merry Christmas!"
    )

    # Scan full guide text for zero banned jargon!
    full_txt = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
    check_no_jargon(full_txt, "Beginner Build Guide")
    doc.save(docx_out)

    # Export crisp illustrated 2-page PDF via ReportLab!
    pdf_doc = SimpleDocTemplate(
        str(pdf_out),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    styles = getSampleStyleSheet()
    st_title = ParagraphStyle("T", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=rl_colors.HexColor("#0F2A1E"), spaceAfter=4)
    st_sub = ParagraphStyle("S", parent=styles["Normal"], fontName="Helvetica-Oblique", fontSize=10, textColor=rl_colors.HexColor("#148A52"), alignment=1, spaceAfter=10)
    st_h = ParagraphStyle("H", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, textColor=rl_colors.HexColor("#14382A"), spaceBefore=10, spaceAfter=4)
    st_body = ParagraphStyle("B", parent=styles["Normal"], fontName="Helvetica", fontSize=9.6, leading=13.5, spaceAfter=4)
    st_bul = ParagraphStyle("BL", parent=st_body, leftIndent=14, bulletIndent=4)

    story = [
        Paragraph("How to Print & Customize: Digital Cash Gift Card", st_title),
        Paragraph("@CosplayDad3D Easy Step-by-Step Guide  •  5-Plate AMS .3MF + MakerWorld Customizer", st_sub),
        Paragraph(
            "Giving Apple Cash, Greenlight, Venmo, or another digital gift? This 4-color 3D-printed card turns a digital "
            "transfer into a real gift they can unwrap — with a smooth white write-in strip ready for any black Sharpie!",
            st_body,
        ),
        Spacer(1, 4),
        RLImage(str(lab_dir / "02_All_4_Variants_3D_Hero_Grid.jpg"), width=6.2 * inch, height=4.15 * inch),
        Spacer(1, 6),
        Paragraph("1. AMS Filament Slots (Bambu PLA Basic — 0.20 mm Layers, 3 Wall Loops, 25% Gyroid Infill)", st_h),
    ]

    t1_data = [
        ["AMS Slot", "Filament Color", "What It Prints"],
        ["Slot 1", "Crisp White PLA", "Text, icons, write-in strip & hidden bright backing layer"],
        ["Slot 2", "Apple Cash Green PLA", "Border frame, $ sign, contactless waves, holly & arcs"],
        ["Slot 3", "Holiday Red PLA", "Merry Christmas pill banner, holly berries, sparkle & heart"],
        ["Slot 4", "Matte Black PLA", "Main card face, solid black rim & smooth beveled back"],
    ]
    t1 = Table(t1_data, colWidths=[0.9 * inch, 1.8 * inch, 4.5 * inch])
    t1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#14382A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), rl_colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F3F7F5")]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#C5D6CE")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t1)

    story.append(Paragraph("2. Pick Your Plate in Bambu Studio (No Supports, No Brim, Only 11 Swaps!)", st_h))
    t2_data = [
        ["Plate", "Included Card(s) (95 x 60 x 2.4 mm)", "Time", "Total PLA", "Fits A1 Mini?"],
        ["Plate 1", "1x From: Mom & Dad (blank white To: strip)", "1h 03m", "20.7 g", "Yes"],
        ["Plate 2", "1x From: Dad (blank white To: strip)", "1h 03m", "20.6 g", "Yes"],
        ["Plate 3", "1x From: Mom (blank white To: strip)", "1h 03m", "20.8 g", "Yes"],
        ["Plate 4", "1x Double Blank (blank To: & From: strips)", "1h 02m", "20.8 g", "Yes"],
        ["Plate 5", "All 4 Cards Together (2x2 combo — still 11 swaps!)", "2h 52m", "69.1 g", "P2S/P1S/X1C/A1"],
    ]
    t2 = Table(t2_data, colWidths=[0.75 * inch, 3.15 * inch, 0.8 * inch, 0.85 * inch, 1.65 * inch])
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#14382A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), rl_colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [rl_colors.white, rl_colors.HexColor("#F3F7F5")]),
        ("GRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#C5D6CE")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t2)

    story.append(Paragraph("3. Customize Brand, Occasion, Amount & Names on MakerWorld", st_h))
    story.append(RLImage(str(lab_dir / "04_OpenSCAD_Customizer_4Brand_ProofGrid.jpg"), width=5.6 * inch, height=3.65 * inch))
    story.append(Spacer(1, 4))
    for b_txt in [
        "<b>Card Brand:</b> Pick Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, or Gift Card — matching logos and colors update automatically.",
        "<b>Occasion &amp; Amount:</b> Pick Merry Christmas, Happy Birthday, Happy Holidays, Congrats!, Thank You, Just Because, or Custom, and type any dollar amount.",
        "<b>To &amp; From:</b> Leave blank for a Sharpie-ready white write-in strip, or type names to print them directly into the card.",
        "<b>Print Face-Down Option:</b> Leave unchecked while previewing so you can read the front, then check <i>Print_Face_Down</i> before downloading for a smooth Textured PEI finish!",
        "<b>Need a hand?</b> Visit <b>https://cosplaydad3d.web.app</b> (@CosplayDad3D Builder Support) anytime!",
    ]:
        story.append(Paragraph(f"• {b_txt}", st_bul))

    pdf_doc.build(story)
    shutil.copy2(pdf_out, mwr_pdf)
    return docx_out, mwr_pdf


# ---------------------------------------------------------------------------
# 00_MAKERWORLD_UPLOAD_ANSWERS.docx + MODEL_LISTING.md
# ---------------------------------------------------------------------------
def build_makerworld_upload_docs(pkg_dir: Path, mwr_dir: Path) -> Tuple[Path, Path]:
    docx_path = mwr_dir / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    md_path = pkg_dir / "MODEL_LISTING.md"
    tags_str = ", ".join(TAGS_10)

    # Shared reality-synced description text (plain English, zero banned jargon!)
    desc_sections = [
        (
            "Turn Digital Cash Into a Real Gift They Can Unwrap!",
            "Giving Apple Cash, Greenlight, Venmo, or another digital gift for Christmas or a birthday? "
            "Handing over a text notification is boring — this crisp 4-color 3D-printed card turns any digital transfer "
            "into a sleek keepsake card they can unwrap, complete with a flush white write-in strip so you can write their "
            "name with a regular black Sharpie!",
        ),
        (
            "What's Included (5-Plate .3MF + Easy Customizer)",
            "Ready to print right away with the 5-plate Bambu Studio profile (pre-configured for a Bambu Lab P2S 0.4 mm nozzle "
            "using Bambu PLA Basic, and Plates 1–4 also fit right on an A1 Mini!), PLUS an easy MakerWorld Customizer (.scad) "
            "if you want a different brand, holiday, dollar amount, or printed names:\n"
            "- Plate 1: 1x From: Mom & Dad card (blank white To: write-in strip) — 1h 03m, 20.7 g PLA\n"
            "- Plate 2: 1x From: Dad card (blank white To: write-in strip) — 1h 03m, 20.6 g PLA\n"
            "- Plate 3: 1x From: Mom card (blank white To: write-in strip) — 1h 03m, 20.8 g PLA\n"
            "- Plate 4: 1x Double Blank card (blank white To: and From: write-in strips) — 1h 02m, 20.8 g PLA\n"
            "- Plate 5: All 4 Cards Together on one plate — 2h 52m, 69.1 g PLA (still only 11 color swaps total!)",
        ),
        (
            "Customize Your Own Card in 10 Seconds (Click Customize!)",
            "Want Greenlight for a birthday, Venmo for graduation, or a $25 / $50 / $200 card? "
            "Hit the green Customize button on this page and pick from 6 simple options:\n"
            "- Card Brand: Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, or Gift Card (logos & colors switch automatically!)\n"
            "- Occasion: Merry Christmas, Happy Birthday, Happy Holidays, Congrats!, Thank You, Just Because, or Custom\n"
            "- Amount: Any value ($25, $50, $100, etc.)\n"
            "- To & From Names: Leave blank for a Sharpie-ready white write-in strip, or type names to print them directly\n"
            "- Print Face-Down Toggle: Preview right-side up, then check Print_Face_Down before downloading for a smooth Textured PEI finish!",
        ),
        (
            "Print Settings (Already Set Up in the 5-Plate .3MF!)",
            "- Card Size: 95.0 x 60.0 x 2.4 mm (fits A1 Mini 180x180 mm on Plates 1–4; Plate 5 fits P2S / P1S / X1C / A1)\n"
            "- Printer Profile: Bambu Lab P2S 0.4 nozzle (Textured PEI Plate)\n"
            "- Layer Height: 0.20 mm layers (0.20 mm initial layer)\n"
            "- Walls & Infill: 3 wall loops, 25% gyroid infill, 6 top and 6 bottom solid layers for a rigid credit-card feel\n"
            "- Supports & Brim: Support-free (no supports), no brim\n"
            "- Filament: Bambu PLA Basic — Slot 1 White, Slot 2 Green, Slot 3 Red, Slot 4 Matte Black\n"
            "- Fast AMS Efficiency: Only 11 filament swaps per plate — plus a hidden white backing layer behind the front graphics so white, green, and red stay bright over matte black!",
        ),
    ]

    doc = docx.Document()
    h0 = doc.add_heading("MW_263 — MakerWorld Upload Answers (STAGE 1)", level=0)
    h0.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_banner = doc.add_paragraph()
    r_b = p_banner.add_run(
        "STAGE 1 STATUS: CAD, 5-Plate .3MF, OpenSCAD Customizer, 4:3 CAD Story Slides (06–09), and PDF Guide (10) are ready! "
        "HOLD SLOTS 01–05 OPEN until you print a physical card and snap 3 real camera photos (Hero Angle, Sharpie Detail, and Bambu PEI Build Plate)."
    )
    r_b.bold = True
    r_b.font.color.rgb = RGBColor(180, 40, 20)

    # Section 1
    doc.add_heading("Section 1 — Top Upload & Raw File Settings (Step 1)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Field", "Exact Setting / File"],
        [
            ["Model Type", "Original"],
            ["Raw Model File(s)", "Digital_Gift_Card_Customizer.scad (enables MakerWorld's green Customize button!)"],
            ["Raw File Note", "Clean 6-field OpenSCAD Customizer: 7 digital cash/gift card brands, 7 occasions, any amount, printed or Sharpie write-in To/From."],
            ["Open Source Checkbox", "UNCHECKED (OFF) — keeps the green Customize button active while protecting your raw .scad source!"],
            ["Laser & Cut model?", "No"],
        ],
    )

    # Section 2
    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Slot", "File Name in MakerWorld_Ready/", "Status"],
        [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg", "PENDING STAGE 2 (real print photo!)"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "PENDING STAGE 2 (real print photo!)"],
            ["* Real life photos (1–3)", "03_RealLife_1_... / 04_RealLife_2_... / 05_RealLife_3_BuildPlate_4x3.jpg", "PENDING STAGE 2 (3 clean phone photos, NO text!)"],
            ["Model Pictures (#1–#4)", "06_Gallery_1_All_4_Cards_CAD_4x3.jpg through 09_Gallery_4_5Plate_Bambu_Layout_CAD_4x3.jpg", "READY NOW (2400x1800 labeled CAD renders)"],
            ["Documentation (PDF)", "10_DOC_Quick_Print_And_Customizer_Guide.pdf", "READY NOW (2-page beginner guide)"],
            ["Step 3 Print Profile", "AppleCash_100_Holiday_GiftCard_5Plate_Pack_4Color_AMS.3mf", "READY NOW (5-plate 4-color AMS P2S .3mf)"],
        ],
    )

    # Section 3
    doc.add_heading("Section 3 — Model Information, Category, 10 Tags & License (Step 2)", level=1)
    for idx, t in enumerate(TITLES, start=1):
        p = doc.add_paragraph()
        r = p.add_run(f"Option {idx} [{len(t)}/50 chars]: ")
        r.bold = True
        p.add_run(t)

    p_cat = doc.add_paragraph()
    p_cat.add_run("Category: ").bold = True
    p_cat.add_run(CATEGORY_LIVE)

    p_tags = doc.add_paragraph()
    p_tags.add_run("Tags (10/10): ").bold = True
    p_tags.add_run(tags_str)

    _add_styled_table(
        doc,
        ["License / Program Question", "Exact Selection"],
        [
            ["Allow adaptations to be shared?", "No"],
            ["Allow commercial uses?", "No"],
            ["Allow sharing or redistributing?", "No"],
            ["Supported only through Bambu Handy?", "No (CRITICAL: must be No so Web Customizer & Bambu Studio work!)"],
            ["Resulting License", "Standard Digital File License"],
            ["Visibility", "Public"],
            ["AI-Generated (AIGC)", "AIGC = NO (100% hand-coded parametric CAD & OpenSCAD — zero AI sculpts!)"],
            ["Join Exclusive Model Program", "Exclusive = ON (eligible for +10% to +25% bonus points if published exclusively on MakerWorld! If cross-posting elsewhere, set Exclusive = OFF)"],
        ],
    )

    # Section 4
    doc.add_heading("Section 4 — Copy-Paste Description & Boost Me Popup", level=1)
    doc.add_paragraph("--- START COPY ---")
    for sec_h, sec_b in desc_sections:
        doc.add_heading(sec_h, level=2)
        for line in sec_b.split("\n"):
            if line.startswith("- "):
                doc.add_paragraph(line[2:], style="List Bullet")
            else:
                doc.add_paragraph(line)
    doc.add_paragraph("PDF Print & Customizer Guide included in the Documentation section below!")
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy", level=2)
    p_bt = doc.add_paragraph()
    p_bt.add_run("Boost Title (47/60 chars): ").bold = True
    p_bt.add_run("Saved Your Last-Minute Christmas Gift? Boost! 🎄")
    p_bm = doc.add_paragraph()
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(
        "If this customizable gift card saved your holiday gift wrapping, a quick Boost or photo of your print means the world to a fellow maker dad! "
        "Drop a comment if you want another brand or occasion added to the Customizer."
    )

    # Section 5
    doc.add_heading("Section 5 — Step 3 (Add Print Profile ->) Answers", level=1)
    _add_styled_table(
        doc,
        ["Print Profile Field", "Copy-Paste Value"],
        [
            [".3MF File to Upload", "AppleCash_100_Holiday_GiftCard_5Plate_Pack_4Color_AMS.3mf"],
            [f"Print Profile Name [{len(PROFILE_NAME)}/50]", PROFILE_NAME],
            ["Print Profile Cover Photo", "05_RealLife_3_BuildPlate_4x3.jpg (Stage 2: real photo on Bambu Textured PEI bed!)"],
            [
                "Print Profile Description",
                "Verified 5-plate 4-color AMS profile for Bambu Lab P2S 0.4 nozzle (Textured PEI Plate, Bambu PLA Basic: Slot 1 White, Slot 2 Green, Slot 3 Red, Slot 4 Matte Black). "
                "0.20 mm layer height (0.20 mm initial layer), 3 wall loops, 25% gyroid infill, 6 top & 6 bottom solid layers, no supports, no brim, only 11 filament swaps per plate! "
                "Plates 1–4 are single cards (Mom & Dad, Dad, Mom, Double Blank — ~1h 02m each, ~21 g, fits A1 Mini); Plate 5 prints all 4 cards together (2h 52m, 69.1 g, still only 11 swaps). "
                "Click the green Customize button on the model page for Greenlight, Venmo, Cash App, PayPal, Zelle, Birthdays, or custom amounts!",
            ],
        ],
    )

    full_docx_txt = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
    check_no_jargon(full_docx_txt, "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    assert_ip_safe(full_docx_txt, "00_MAKERWORLD_UPLOAD_ANSWERS.docx")
    doc.save(docx_path)

    # Canonical MODEL_LISTING.md synced 1:1!
    md_lines = [
        f"# {MODEL_FOLDER}",
        "",
        "> **Status:** `STAGE 1 — READY FOR TEST PRINT & REAL PHOTOS (SLOTS 01–05)`",
        "",
        f"- Primary Title ({len(TITLES[0])}/50): {TITLES[0]}",
        f"- Category: {CATEGORY_LIVE}",
        f"- Tags: {tags_str}",
        "- **License:** Standard Digital File License (`Open Source = OFF`, `Bambu Handy Only = No`)",
        "- **AIGC:** `AIGC = NO` (100% hand-coded parametric CAD & OpenSCAD) | `Exclusive = ON` (if MakerWorld-exclusive; `Exclusive = OFF` if cross-posted)",
        "- **3MF Profile:** `AppleCash_100_Holiday_GiftCard_5Plate_Pack_4Color_AMS.3mf` (`Bambu Lab P2S 0.4 nozzle`, Textured PEI Plate, Bambu PLA Basic, `0.20 mm` layer height, `0.20 mm` initial layer, `3 wall loops`, `25% gyroid` infill, no supports, no brim, `5` plates, `11` filament swaps per plate)",
        "- **OpenSCAD Customizer:** `Digital_Gift_Card_Customizer.scad` (7 brands: Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, Gift Card; 7 occasions; custom amount; printed or Sharpie write-in To/From)",
        "- **Dimensions:** `95.0 x 60.0 x 2.4 mm` per card (`Plates 1–4` single cards fit `A1 Mini` `180 x 180 mm`; `Plate 5` 4-card pack spans `203 x 136 mm` and fits `P2S / P1S / X1C / A1`)",
        "",
        "## Print Plates",
        "| Plate | Contents | Time | Filament (PLA) | Swaps |",
        "| :--- | :--- | :---: | :---: | :---: |",
        "| Plate 1 | 1x From: Mom & Dad (blank white To: strip) | 1h 03m | 20.7 g | 11 |",
        "| Plate 2 | 1x From: Dad (blank white To: strip) | 1h 03m | 20.6 g | 11 |",
        "| Plate 3 | 1x From: Mom (blank white To: strip) | 1h 03m | 20.8 g | 11 |",
        "| Plate 4 | 1x Double Blank (To: & From: white strips) | 1h 02m | 20.8 g | 11 |",
        "| Plate 5 | All 4 Cards Together (2x2 combo) | 2h 52m | 69.1 g | 11 |",
        "",
        "## Stage 2 Real-Photo Shot List (Drop in `01_Inbox_Drop/`)",
        "1. `03_RealLife_1_HeroAngle_4x3.jpg` — Angled tabletop shot of the printed card(s) with a black Sharpie beside it (off the build plate!).",
        "2. `04_RealLife_2_DetailAngle_4x3.jpg` — Close-up showing the smooth face-down Textured PEI surface and crisp multicolor letters.",
        "3. `05_RealLife_3_BuildPlate_4x3.jpg` — Printed card(s) sitting on the Bambu Textured PEI build plate (also used as the Step 3 Print Profile cover!).",
    ]
    md_text = "\n".join(md_lines) + "\n"
    check_no_jargon(md_text, "MODEL_LISTING.md")
    assert_ip_safe(md_text, "MODEL_LISTING.md")
    md_path.write_text(md_text, encoding="utf-8")
    return docx_path, md_path


# ---------------------------------------------------------------------------
# Instagram Instructions DOCX (3:4 Native Vertical Carousel)
# ---------------------------------------------------------------------------
def build_instagram_docx(ig_dir: Path) -> Path:
    ig_docx = ig_dir / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx"
    doc = docx.Document()
    doc.add_heading("MW_263 — Instagram Carousel & Ad Instructions (3:4 Vertical)", level=0)

    p = doc.add_paragraph()
    r = p.add_run(
        "STAGE 1 STATUS: Slides 02–05 (native 1440x1920 3:4 vertical) are ready! "
        "Slide 01 is held open for your real printed photo (with a Sharpie next to the card) so your Instagram grid leads with a real physical print."
    )
    r.bold = True

    doc.add_heading("1. Carousel Slide Order (Exact 3:4 Vertical — 1440x1920)", level=1)
    _add_styled_table(
        doc,
        ["Slide", "File Name", "Notes"],
        [
            ["Slide 1", "PENDING STAGE 2 (real print photo)", "Crop your best real printed card photo to 3:4 (1440x1920)"],
            ["Slide 2", "02_IG_All_4_Cards_3x4.jpg", "All 4 ready-to-print holiday cards (Mom & Dad, Dad, Mom, Double Blank)"],
            ["Slide 3", "03_IG_Customizer_7Brands_3x4.jpg", "Free MakerWorld Customizer — 7 brands & 7 occasions"],
            ["Slide 4", "04_IG_Sharpie_And_11Swaps_3x4.jpg", "Only 11 AMS swaps, no supports, Sharpie-ready white write-in strip"],
            ["Slide 5", "05_IG_MakerWorld_CTA_EndCard_3x4.jpg", "@CosplayDad3D MakerWorld Download CTA (Comment GIFTCARD)"],
        ],
    )

    doc.add_heading("2. Copy-Paste Organic Caption", level=1)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "Giving Apple Cash, Greenlight, or Venmo for Christmas? Don't just send a text notification — "
        "print a sleek 4-color gift card they can actually unwrap! 🎄💳\n\n"
        "Every card has a flush matte-white write-in strip so you can fill in their name with a regular black Sharpie "
        "(zero black bleed-through!), prints flat with no supports in about an hour, and takes only 11 color swaps on an AMS.\n\n"
        "Included FREE on MakerWorld:\n"
        "• 5-Plate .3MF (Mom & Dad, Dad, Mom, Double Blank, plus an All-4 Combo plate!)\n"
        "• Simple 6-box MakerWorld Customizer for Apple Cash, Greenlight, Cash App, Venmo, PayPal, Zelle, Birthdays, Congrats & any dollar amount!\n\n"
        'Comment "GIFTCARD" and I\'ll send the MakerWorld link straight to your DMs (or tap the link in bio @CosplayDad3D)!\n\n'
        "#3dprinting #3dprinted #makerworld #bambulab #ams #christmasgift #stockingstuffer #giftcard #customizable #cosplaydad3d"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("3. ManyChat / Story Sticker / Meta Ads Manager Setup", level=1)
    _add_styled_table(
        doc,
        ["Channel", "Setup"],
        [
            ["Comment-to-DM Keyword", "GIFTCARD"],
            ["Story Link Sticker", "Label: FREE GIFT CARD .3MF + CUSTOMIZER (stamp live URL right after publishing!)"],
            ["Desktop Meta Ads Manager", "Interest targeting: 3D Printing AND Bambu Lab / Makers / DIY Crafts ($5/day traffic test — avoid 30% iOS Boost fee!)"],
        ],
    )

    txt = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
    check_no_jargon(txt, "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    assert_ip_safe(txt, "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    doc.save(ig_docx)
    return ig_docx


# ---------------------------------------------------------------------------
# Main Stage-1 Orchestrator
# ---------------------------------------------------------------------------
def main() -> int:
    dr = find_drive_root()
    ws = find_workspace_root()
    lab_dir = dr / "_Labs" / "apple_cash_gift_card"
    pkg_dir = dr / "04_MakerWorld_Models" / MODEL_FOLDER

    stl_dest = pkg_dir / "05_Final_STL_Under500k"
    tmf_dest = pkg_dir / "06_Bambu_3MF_Profile"
    real_dir = pkg_dir / "07_Real_Print_Photos"
    cad_r_dir = real_dir / "CAD_Renders"
    guide_dir = pkg_dir / "08_Build_Guide"
    mwr_dir = pkg_dir / "MakerWorld_Ready"
    ig_dir = pkg_dir / "Instagram_Ready"

    for d in (stl_dest, tmf_dest, real_dir, cad_r_dir, guide_dir, mwr_dir, ig_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. Stage canonical STLs, .3mf, .scad, and CAD renders
    for stl_p in sorted((lab_dir / "stls").glob("*.stl")):
        shutil.copy2(stl_p, stl_dest / stl_p.name)

    tmf_src = lab_dir / "AppleCash_100_Holiday_GiftCard_5Plate_Pack_4Color_AMS.3mf"
    audit_src = lab_dir / "AppleCash_100_Holiday_GiftCard_5Plate_Pack_4Color_AMS_PlateAudit_3D.jpg"
    scad_src = ws / "labs" / "active" / "apple_cash_gift_card" / "Digital_Gift_Card_Customizer.scad"

    assert tmf_src.exists(), f"Missing 5-plate .3mf: {tmf_src}"
    assert scad_src.exists(), f"Missing .scad customizer: {scad_src}"

    shutil.copy2(tmf_src, tmf_dest / tmf_src.name)
    shutil.copy2(tmf_src, mwr_dir / tmf_src.name)
    if audit_src.exists():
        shutil.copy2(audit_src, tmf_dest / audit_src.name)
    shutil.copy2(scad_src, mwr_dir / scad_src.name)
    shutil.copy2(scad_src, pkg_dir / scad_src.name)

    for render_p in sorted(lab_dir.glob("0[1-4]_*.jpg")):
        shutil.copy2(render_p, cad_r_dir / render_p.name)

    # 2. Generate 4x3 MakerWorld CAD Story Slides (06_..09_)
    mw_slides = build_mw_gallery_slides(lab_dir, mwr_dir)
    print(f"[MW Gallery] Built {len(mw_slides)} labeled 2400x1800 CAD story slides.")

    # 3. Generate Beginner PDF + Editable DOCX Guide
    g_docx, g_pdf = build_beginner_guide_pdf_and_docx(lab_dir, guide_dir, mwr_dir)
    print(f"[Guide PDF] Built {g_pdf.name} ({g_pdf.stat().st_size / 1024:.1f} KB)")

    # 4. Generate 00_MAKERWORLD_UPLOAD_ANSWERS.docx + MODEL_LISTING.md
    u_docx, ml_md = build_makerworld_upload_docs(pkg_dir, mwr_dir)
    print(f"[Upload Docs] Built {u_docx.name} & {ml_md.name}")

    # 5. Generate Native 3:4 (1440x1920) Instagram Carousel Slides (02_..05_) + Instructions DOCX
    ig_slides = build_instagram_slides(lab_dir, ig_dir)
    ig_docx = build_instagram_docx(ig_dir)
    print(f"[Instagram 3:4] Built {len(ig_slides)} native 1440x1920 slides + {ig_docx.name}")

    # 6. Run official Facebook_And_Community_Ready builder (Stage-1 mode -> clean empty media + Brag Guide + Shot List!)
    fb_script = ws / "scripts" / "build_facebook_community_ready.py"
    subprocess.run(
        [sys.executable, str(fb_script), MODEL_FOLDER, "--archetype", "utility_parametric"],
        check=True,
    )
    # Sync FB Brag Guide's generic boilerplate slicer line 1:1 to our actual saved .3mf values!
    fb_docx = pkg_dir / "Facebook_And_Community_Ready" / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx"
    if fb_docx.exists():
        fdoc = docx.Document(fb_docx)
        repl_pairs = [
            ("0.16 mm – 0.20 mm layers | 3 walls | 10%–15% Gyroid", "0.20 mm layers | 3 wall loops | 25% gyroid infill"),
            ("0.16 mm – 0.20 mm layer height, 3 walls, 10%–15% Gyroid", "0.20 mm layer height, 3 wall loops, 25% gyroid infill"),
            ("PLA / Silk PLA", "Bambu PLA Basic (4-Color AMS)"),
        ]
        for para in fdoc.paragraphs:
            for old_s, new_s in repl_pairs:
                if old_s in para.text:
                    para.text = para.text.replace(old_s, new_s)
        fdoc.save(fb_docx)
    print(f"\n[STAGE 1 COMPLETE] Packaged -> {pkg_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
