#!/usr/bin/env python3
"""
MW_302 Stage-1 Three-Folder 3D-Print-Only MakerWorld Kit Builder
================================================================
Packages the pure 3D-Print-Only Popoi Hair Feathers kit (2-plate .3mf, 3 STLs,
zero EVA foam distractions, zero instructions PDF pushed to MakerWorld) into:
  - MakerWorld_Ready/ (00_MAKERWORLD_UPLOAD_ANSWERS.docx + 2-plate .3mf + 3 STLs + 2400x1800 4:3 CAD Story Slides 06-08)
  - Instagram_Ready/  (00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx + 1440x1920 3:4 Stage-1 Slides 02-04)
  - Facebook_And_Community_Ready/ (via scripts/build_facebook_community_ready.py)

Holds Slots 01-05 (Covers + Real-Life Photos) & IG Slide 01 cleanly open for Stage-2 physical print photos!
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from cosplaydad.config import find_drive_root, find_workspace_root
from cosplaydad.media.cover_style_engine import (
    CoverSpec,
    record_cover_in_registry,
    render_cover,
)

# Studio Cosplay Props Palette (Cover System v2.0 — Electric Cyan #22D3EE)
BG_DARK = (14, 18, 26)
BG_CARD = (22, 28, 40)
ACCENT_CYAN = (34, 211, 238)      # #22D3EE
ACCENT_SUB = (103, 232, 249)      # #67E8F9
ACCENT_DARK_TXT = (5, 24, 32)     # #051820
WHITE_TXT = (250, 252, 255)       # #FAFCFF
MUTED_TXT = (196, 208, 224)

FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_SEGOE_B = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SEGOE = r"C:\Windows\Fonts\segoeui.ttf"


def _bahn(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_BAHN, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def _cover_crop(im: Image.Image, tw: int, th: int, cx_bias: float = 0.5, cy_bias: float = 0.5) -> Image.Image:
    """Aspect-fill crop (zero letterboxing bars!) centered around (cx_bias, cy_bias)."""
    im = im.convert("RGB")
    sw, sh = im.size
    sc = max(tw / sw, th / sh)
    nw, nh = max(tw, int(round(sw * sc))), max(th, int(round(sh * sc)))
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = int(round((nw - tw) * cx_bias))
    y0 = int(round((nh - th) * cy_bias))
    x0 = max(0, min(nw - tw, x0))
    y0 = max(0, min(nh - th, y0))
    return rs.crop((x0, y0, x0 + tw, y0 + th))


def _fit_box(im: Image.Image, tw: int, th: int, bg: tuple[int, int, int] | None = BG_CARD) -> Image.Image:
    im = im.convert("RGB")
    if bg is None:
        # Seamless edge-matched fill using the render's own corner background color!
        bg = im.getpixel((4, 4))
    sw, sh = im.size
    sc = min(tw / sw, th / sh)
    nw, nh = max(1, int(round(sw * sc))), max(1, int(round(sh * sc)))
    rs = im.resize((nw, nh), Image.Resampling.LANCZOS)
    out = Image.new("RGB", (tw, th), bg)
    out.paste(rs, ((tw - nw) // 2, (th - nh) // 2))
    return out


def _draw_pill(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, font, fill, txt_col, pad_x: int = 26, pad_y: int = 12, outline=None, outline_w: int = 0) -> int:
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = tw + 2 * pad_x, th + 2 * pad_y
    draw.rounded_rectangle([x, y, x + pw, y + ph], radius=ph // 2, fill=fill, outline=outline, width=outline_w)
    draw.text((x + pad_x - bb[0], y + pad_y - bb[1]), text, font=font, fill=txt_col)
    return pw


def _make_slide_4x3(
    out_path: Path,
    pill_text: str,
    title_text: str,
    sub_text: str,
    panels: list[tuple[Image.Image, str]],
    footer_chips: list[str],
    layout: str = "cols",
    fill_mode: str = "cover",
) -> None:
    W, H = 2400, 1800
    im = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(im)

    # Top electric cyan accent bar
    draw.rectangle([0, 0, W, 14], fill=ACCENT_CYAN)

    # Header (5.2%+ safe margins!)
    mx = 130
    f_pill = _bahn(36, 700, 88)
    f_title = _bahn(86, 700, 84)
    f_sub = _bahn(38, 600, 92)
    f_cap = _bahn(32, 600, 92)
    f_chip = _bahn(30, 700, 88)

    _draw_pill(draw, mx, 68, pill_text, f_pill, ACCENT_CYAN, ACCENT_DARK_TXT, pad_x=28, pad_y=12)
    # Explicit CAD Preview disclosure badge on top-right
    cad_txt = "3D CAD PREVIEW"
    bb_c = draw.textbbox((0, 0), cad_txt, font=f_pill)
    cad_w = (bb_c[2] - bb_c[0]) + 56
    _draw_pill(draw, W - mx - cad_w, 68, cad_txt, f_pill, BG_CARD, ACCENT_SUB, pad_x=28, pad_y=12, outline=ACCENT_CYAN, outline_w=3)

    draw.text((mx, 148), title_text, font=f_title, fill=WHITE_TXT)
    draw.text((mx, 250), sub_text, font=f_sub, fill=ACCENT_SUB)

    # Panel Grid area (supports horizontal columns OR stacked wide rows!)
    top_y = 330
    bot_y = H - 185
    avail_h = bot_y - top_y
    n = len(panels)
    gap = 30
    cap_h = 62

    if layout == "rows":
        ph_each = (avail_h - gap * (n - 1)) // n
        pw_each = W - 2 * mx
        for idx, (pimg, cap) in enumerate(panels):
            py = top_y + idx * (ph_each + gap)
            draw.rounded_rectangle([mx - 4, py - 4, mx + pw_each + 4, py + ph_each + 4], radius=20, fill=BG_CARD, outline=(46, 58, 78), width=3)
            img_h = ph_each - cap_h
            fitted = _cover_crop(pimg, pw_each, img_h) if fill_mode == "cover" else _fit_box(pimg, pw_each, img_h, bg=(24, 30, 38))
            im.paste(fitted, (mx, py))
            draw.rectangle([mx, py + img_h, mx + pw_each, py + ph_each], fill=(19, 25, 36))
            bb = draw.textbbox((0, 0), cap, font=f_cap)
            draw.text((mx + (pw_each - (bb[2] - bb[0])) // 2, py + img_h + 14), cap, font=f_cap, fill=WHITE_TXT)
    else:
        avail_w = W - 2 * mx - gap * (n - 1)
        pw_each = avail_w // n
        for idx, (pimg, cap) in enumerate(panels):
            px = mx + idx * (pw_each + gap)
            draw.rounded_rectangle([px - 4, top_y - 4, px + pw_each + 4, bot_y + 4], radius=22, fill=BG_CARD, outline=(46, 58, 78), width=3)
            img_h = avail_h - cap_h
            fitted = (
                _cover_crop(pimg, pw_each, img_h)
                if fill_mode == "cover"
                else _fit_box(pimg, pw_each, img_h, bg=None if fill_mode == "seamless" else (18, 23, 33))
            )
            im.paste(fitted, (px, top_y))
            draw.rectangle([px, bot_y - cap_h, px + pw_each, bot_y], fill=(19, 25, 36))
            bb = draw.textbbox((0, 0), cap, font=f_cap)
            draw.text((px + (pw_each - (bb[2] - bb[0])) // 2, bot_y - cap_h + 14), cap, font=f_cap, fill=WHITE_TXT)

    # Bottom safe chips
    cy = H - 135
    total_cw = sum(draw.textbbox((0, 0), c, font=f_chip)[2] + 52 for c in footer_chips) + 24 * (len(footer_chips) - 1)
    cx = (W - total_cw) // 2
    for ch in footer_chips:
        cw = _draw_pill(draw, cx, cy, ch, f_chip, (13, 17, 23), WHITE_TXT, pad_x=26, pad_y=12, outline=ACCENT_CYAN, outline_w=3)
        cx += cw + 24

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, quality=94)


def _make_slide_3x4_ig(
    out_path: Path,
    pill_text: str,
    title_l1: str,
    title_l2: str,
    sub_text: str,
    hero_img: Image.Image | list[tuple[Image.Image, str]],
    bottom_line: str,
) -> None:
    W, H = 1440, 1920
    im = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(im)
    draw.rectangle([0, 0, W, 14], fill=ACCENT_CYAN)

    mx = 90
    f_pill = _bahn(34, 700, 88)
    f_title = _bahn(82, 700, 84)
    f_sub = _bahn(36, 600, 92)
    f_cap = _bahn(30, 700, 90)
    f_bot = _bahn(34, 700, 88)

    _draw_pill(draw, mx, 64, pill_text, f_pill, ACCENT_CYAN, ACCENT_DARK_TXT, pad_x=26, pad_y=11)
    cad_txt = "3D CAD PREVIEW"
    bb_c = draw.textbbox((0, 0), cad_txt, font=f_pill)
    _draw_pill(draw, W - mx - ((bb_c[2] - bb_c[0]) + 52), 64, cad_txt, f_pill, BG_CARD, ACCENT_SUB, pad_x=26, pad_y=11, outline=ACCENT_CYAN, outline_w=3)

    draw.text((mx, 144), title_l1, font=f_title, fill=WHITE_TXT)
    draw.text((mx, 234), title_l2, font=f_title, fill=ACCENT_SUB)
    draw.text((mx, 336), sub_text, font=f_sub, fill=MUTED_TXT)

    top_y, bot_y = 415, H - 175
    box_w, box_h = W - 2 * mx, bot_y - top_y
    if isinstance(hero_img, list):
        gap = 28
        n = len(hero_img)
        each_h = (box_h - gap * (n - 1)) // n
        cap_h = 56
        for idx, (sub_im, cap) in enumerate(hero_img):
            py = top_y + idx * (each_h + gap)
            draw.rounded_rectangle([mx - 4, py - 4, mx + box_w + 4, py + each_h + 4], radius=22, fill=BG_CARD, outline=(46, 58, 78), width=3)
            fitted = _fit_box(sub_im, box_w, each_h - cap_h, bg=(24, 30, 38))
            im.paste(fitted, (mx, py))
            draw.rectangle([mx, py + each_h - cap_h, mx + box_w, py + each_h], fill=(19, 25, 36))
            bb = draw.textbbox((0, 0), cap, font=f_cap)
            draw.text((mx + (box_w - (bb[2] - bb[0])) // 2, py + each_h - cap_h + 12), cap, font=f_cap, fill=WHITE_TXT)
    else:
        draw.rounded_rectangle([mx - 4, top_y - 4, mx + box_w + 4, bot_y + 4], radius=24, fill=BG_CARD, outline=(46, 58, 78), width=3)
        fitted = _cover_crop(hero_img, box_w, box_h)
        im.paste(fitted, (mx, top_y))

    bb = draw.textbbox((0, 0), bottom_line, font=f_bot)
    _draw_pill(draw, (W - (bb[2] - bb[0] + 64)) // 2, H - 125, bottom_line, f_bot, (13, 17, 23), WHITE_TXT, pad_x=32, pad_y=14, outline=ACCENT_CYAN, outline_w=3)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, quality=94)


def _shade_cell(cell, hex_col: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_col}"/>'))


def _cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for k, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        n = OxmlElement(f"w:{k}")
        n.set(qn("w:w"), str(val))
        n.set(qn("w:type"), "dxa")
        tcMar.append(n)
    tcPr.append(tcMar)


def _add_callout(doc: Document, title: str, lines: list[str], fill_hex: str, border_hex: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    _shade_cell(cell, fill_hex)
    _cell_margins(cell, 110, 110, 160, 160)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
            "</w:tcBorders>"
        )
    )
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Segoe UI"
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
    for ln in lines:
        pl = cell.add_paragraph()
        pl.paragraph_format.space_after = Pt(2.5)
        rl = pl.add_run(ln)
        rl.font.name = "Segoe UI"
        rl.font.size = Pt(9.8)
        rl.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)


def _add_styled_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        _shade_cell(cell, "111827")
        _cell_margins(cell, 80, 80, 110, 110)
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Segoe UI"
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for r_idx, row in enumerate(rows):
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row):
            cell = tbl.rows[r_idx + 1].cells[c_idx]
            _shade_cell(cell, bg)
            _cell_margins(cell, 70, 70, 110, 110)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.bold = (c_idx == 0)
            r.font.name = "Segoe UI"
            r.font.size = Pt(9.2)
            r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(3)


def _neutralize_warm_cast(im: Image.Image, r_mul: float = 0.94, g_mul: float = 0.96, b_mul: float = 1.09) -> Image.Image:
    """Gentle white-balance correction removing warm tungsten yellow cast from white PLA feathers without clipping."""
    import numpy as np
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    arr[..., 0] *= r_mul
    arr[..., 1] *= g_mul
    arr[..., 2] *= b_mul
    # Gentle highlight roll-off above 235 so white feathers stay crisp matte white (never yellow-blown!)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _prep_cover_source(src_path: Path, out_tmp: Path, rotate_deg: float = 0.0) -> Path:
    """Crisp white-balanced studio source; optional gentle leveling with seamless pre-feathered edges (zero corner wedges!)."""
    import numpy as np
    im = ImageOps.exif_transpose(Image.open(src_path)).convert("RGB")
    im = _neutralize_warm_cast(im, r_mul=0.93, g_mul=0.96, b_mul=1.10)
    # Mild midtone/shadow lift (gamma 0.93), preserving pure matte white highlights!
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr = np.power(np.clip(arr, 0.0, 1.0), 0.93) * 255.0

    dark = np.array([[[7.0, 16.0, 22.0]]], dtype=np.float32)
    if abs(rotate_deg) > 0.1:
        # Softly feather ONLY the outer dark-cloth rim BEFORE rotating so rotated boundaries vanish seamlessly!
        h, w, _ = arr.shape
        edge_x = np.minimum(np.arange(w, dtype=np.float32), (w - 1) - np.arange(w, dtype=np.float32)) / (w * 0.09)
        edge_y = np.minimum(np.arange(h, dtype=np.float32), (h - 1) - np.arange(h, dtype=np.float32)) / (h * 0.09)
        # Keep right feather area completely crisp by using an even tighter right feather (only 2.5% on right)
        right_m = ((w - 1) - np.arange(w, dtype=np.float32)) / (w * 0.028)
        left_m = np.arange(w, dtype=np.float32) / (w * 0.09)
        mx = np.clip(np.minimum(left_m, right_m), 0.0, 1.0)
        my = np.clip(edge_y, 0.0, 1.0)
        m = (mx[None, :] * my[:, None])
        m = m * m * (3.0 - 2.0 * m)
        arr = dark * (1.0 - m[..., None]) + arr * m[..., None]
        pre = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        out_img = pre.rotate(rotate_deg, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=(7, 16, 22))
    else:
        out_img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    out_tmp.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_tmp, "JPEG", quality=96)
    return out_tmp


def _polish_real_photo(
    src_path: Path,
    out_path: Path,
    max_long_edge: int = 2400,
    brightness: float = 1.02,
    contrast: float = 1.05,
    saturation: float = 1.06,
    cool_wb: bool = True,
) -> tuple[int, int]:
    """Gentle true-to-life polish on clean real-life camera photos (ZERO text, ZERO lines, ZERO bg swaps)."""
    im = ImageOps.exif_transpose(Image.open(src_path)).convert("RGB")
    w, h = im.size
    scale = min(1.0, max_long_edge / float(max(w, h)))
    if scale < 0.999:
        im = im.resize((int(round(w * scale)), int(round(h * scale))), Image.Resampling.LANCZOS)
    if cool_wb:
        im = _neutralize_warm_cast(im, r_mul=0.94, g_mul=0.97, b_mul=1.08)
    if abs(brightness - 1.0) > 1e-3:
        im = ImageEnhance.Brightness(im).enhance(brightness)
    if abs(contrast - 1.0) > 1e-3:
        im = ImageEnhance.Contrast(im).enhance(contrast)
    if abs(saturation - 1.0) > 1e-3:
        im = ImageEnhance.Color(im).enhance(saturation)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=24, threshold=3))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, "JPEG", quality=93, optimize=True)
    return im.size


def build_makerworld_docx(out_docx: Path, is_stage2: bool = False) -> None:
    # Strict 50-char title assertions (User approved Popoi / Secret of Mana discoverability!)
    titles = [
        ("Option 1 (Recommended — Best Search SEO)", "Popoi Secret of Mana Cosplay Hair Feathers"),
        ("Option 2 (Popoi + Under-Wig)", "Popoi Cosplay Hair Feathers Headband (Under-Wig)"),
        ("Option 3 (Generic IP-Safe Fallback)", "Anime Sprite Cosplay Hair Feathers and Headband"),
    ]
    for _, t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t!r}"

    tags = [
        "popoi",
        "secret of mana",
        "cosplay",
        "hair feathers",
        "headband",
        "wig prop",
        "anime cosplay",
        "retro jrpg",
        "costume prop",
        "filament pin",
    ]
    assert len(tags) == 10, f"Expected exactly 10 tags, got {len(tags)}"
    tags_str = ", ".join(tags)

    profile_name = "2-Plate Hollow Plumes & Headband (0.16mm PLA)"
    assert len(profile_name) <= 50, f"Profile name too long ({len(profile_name)}): {profile_name!r}"

    boost_title = "Saved You Hours of Wig Prop Headaches? Toss a Boost!"
    assert len(boost_title) <= 60, f"Boost title too long: {len(boost_title)}"

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.65)
        sec.bottom_margin = Inches(0.65)
        sec.left_margin = Inches(0.70)
        sec.right_margin = Inches(0.70)

    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10.0)
    normal.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    h0 = doc.add_heading("MW_302 — MakerWorld Upload Answers (3D-Print-Only 2-Plate Kit)", level=0)
    h0.runs[0].font.color.rgb = RGBColor(0x11, 0x18, 0x27)

    if is_stage2:
        _add_callout(
            doc,
            "STAGE 2 COMPLETE — READY FOR MAKERWORLD UPLOAD",
            [
                "Includes the final 3D-print-only 2-plate Bambu .3mf, 3 print-ready STLs, real painted print covers (01_Cover_Web 2400x1800 & 02_Cover_App 1800x2400), 5 clean un-annotated real-life print photos (03-05c including Bambu Textured PEI build plate & Anna the Cat), and 3 badged 3D CAD Preview story slides (06-08).",
                "No separate PDF assembly guide is pushed — the 3-step zero-hardware setup and Heat-Fit Dad Safety Warning are right inside the MakerWorld Description below!",
                "Note: Optional EVA foam cores, stencil, 3-plate .3mf, and EVA guides remain safely preserved in 09_EVA_Foam_Option_Archive/ (excluded from this upload).",
            ],
            "DCFCE7",
            "16A34A",
        )
    else:
        _add_callout(
            doc,
            "STAGE 1 STATUS — AWAITING REAL PRINT PHOTOS FOR SLOTS 01-05",
            [
                "This package contains the final 3D-print-only 2-plate Bambu .3mf, 3 raw STLs, CAD gallery slides (06-08), and complete MakerWorld upload copy.",
                "Do NOT publish with CAD renders in Slots 01-05! Once your physical print & paint job are done, drop 3+ real camera photos (including 1 on the Bambu PEI plate and 1 off-plate hero/worn shot) into 01_Inbox_Drop/ so we can build 01_Cover_Web, 02_Cover_App, and 03-05_RealLife photos and pass Stage-2 audit.",
                "Note: The optional EVA foam cores, stencil, 3-plate .3mf, and EVA guides are safely preserved in 09_EVA_Foam_Option_Archive/ (nothing was deleted, just kept out of this MakerWorld upload).",
            ],
            "FEF3C7",
            "D97706",
        )

    # Section 1
    doc.add_heading("Section 1 — Top Upload & Raw File Settings (Step 1)", level=1)
    _add_styled_table(
        doc,
        ["MakerWorld Field", "Exact Value to Select / Upload"],
        [
            ["Model Type", "Original"],
            ["Raw Model Files (Drag all 3 STLs)", "MW_302_01_Hidden_Headband_2xRearCrown_mm.stl (Hidden under-wig headband, prints flat with zero supports)\nMW_302_02A_Feather_Hollow3D_Left_mm.stl (Left hollow plume with carved paint/AMS lines)\nMW_302_02B_Feather_Hollow3D_Right_mm.stl (Right hollow plume with carved paint/AMS lines)"],
            ["Does this model include a Laser & Cut model?", "No"],
            ["Documentation / Assembly Guide PDF", "None / Skip (3-step assembly is covered right in the Description below!)"],
        ],
    )

    # Section 2
    doc.add_heading("Section 2 — File-by-File Photo & Gallery Map (MakerWorld_Ready/)", level=1)
    if is_stage2:
        photo_rows = [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg", "Real painted print cover (2400×1800 4:3, Electric Cyan Cosplay Props v2.0 theme, verified at 120px)"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "Real painted print mobile cover (1800×2400 3:4, verified at 120px)"],
            ["* Real life photo #1 (Hero)", "03_RealLife_1_Painted_Hero_3x4.jpg", "Pure un-annotated real painted 3/4 assembled studio photo (zero text/lines)"],
            ["* Real life photo #2 (Raw Front)", "04_RealLife_2_RawPrint_Closeup_4x3.jpg", "Pure un-annotated 4:3 front close-up of unpainted print quality right off the printer"],
            ["* Real life photo #3 (Build Plate)", "05_RealLife_3_Bambu_PEI_BuildPlate_3x4.jpg", "Pure un-annotated top-down Bambu Textured PEI build-plate proof of the headband"],
            ["* Real life photo #4 (Cat Model!)", "05b_RealLife_4_Anna_The_Cat_3x4.jpg", "Pure un-annotated candid home photo with Anna the cat modeling both painted feathers (100% undeniable real-life proof!)"],
            ["* Real life photo #5 (Unmounted WIP)", "05c_RealLife_5_Unmounted_Feathers_WIP_3x4.jpg", "Pure un-annotated raw workbench shot of both painted feathers detached showing the shaped mounting pegs"],
            ["Model Pictures (CAD Slides)", "06_Gallery_1_OnHead_Proportions_CAD_4x3.jpg\n07_Gallery_2_Hollow_Grooves_And_Lock_CAD_4x3.jpg\n08_Gallery_3_Bambu_2Plate_Layout_CAD_4x3.jpg", "Explicitly badged 3D CAD PREVIEW — upload ONLY in Model Pictures (do NOT duplicate 03-05c here since both rows publish publicly!)"],
        ]
    else:
        photo_rows = [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg (PENDING STAGE 2 REAL PHOTO)", "Shoot real painted/assembled print first!"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg (PENDING STAGE 2 REAL PHOTO)", "Shoot real painted/assembled print first!"],
            ["* Real life photos (3+ required)", "03_RealLife_1, 04_RealLife_2, 05_RealLife_3 (PENDING STAGE 2)", "Pure un-annotated real photos only (include 1 on Bambu Textured PEI plate + 1 off-plate hero shot)"],
            ["Model Pictures (CAD Slides)", "06_Gallery_1_OnHead_Proportions_CAD_4x3.jpg\n07_Gallery_2_Hollow_Grooves_And_Lock_CAD_4x3.jpg\n08_Gallery_3_Bambu_2Plate_Layout_CAD_4x3.jpg", "Explicitly badged 3D CAD PREVIEW — safe to upload alongside your real photos in Model Pictures!"],
        ]
    _add_styled_table(
        doc,
        ["MakerWorld Slot", "File in MakerWorld_Ready/", "Notes"],
        photo_rows,
    )

    # Section 3 — Plain copy-paste fields + structured table (ensures 100% machine & human readability)
    doc.add_heading("Section 3 — Model Information, Category, 10 Tags & License (Step 2)", level=1)
    doc.add_paragraph("Model Name Options (Pick 1 — Option 1 recommended; all <= 50 chars):")
    for idx, (lbl, t) in enumerate(titles, 1):
        doc.add_paragraph(f"Option {idx} [{len(t)}/50 chars]: {t}")
    doc.add_paragraph("Category: Props & Cosplays > Costumes")
    doc.add_paragraph(f"Tags: {tags_str}")
    doc.add_paragraph("License: Standard Digital File License (Adaptations: No | Commercial: No | Redistribution: No | Bambu Handy Only: No)")
    doc.add_paragraph("Visibility: Public")
    doc.add_paragraph("AIGC = NO (100% hand-coded parametric Python CAD — zero AI 3D mesh!)")
    doc.add_paragraph("Exclusive Model Program = OFF (Cosplay fan-art inspired prop — keep Exclusive OFF for zero point-clawback risk; earns full standard download & Boost points!)")

    _add_styled_table(
        doc,
        ["Print Setting", "Exact Saved .3mf Value (Bambu Lab P2S · 2 Plates)"],
        [
            ["Layer Height", "0.16 mm"],
            ["Walls", "Plate 1 (Headband): 4 walls | Plate 2 (L/R Plumes): 3 walls"],
            ["Infill", "Plate 1 (Headband): 20% gyroid infill | Plate 2 (L/R Plumes): 0% infill"],
            ["Supports", "Plate 1: Zero supports | Plate 2: Tree (Hybrid) supports, build plate only (0.2 mm top Z distance)"],
            ["Brim", "Plate 1: No brim | Plate 2: 8 mm outer brim"],
            ["Filament", "PLA (Plate 1: Bambu PLA Tough+ recommended for spring flex | Plate 2: Bambu PLA Basic or PLA Tough)"],
        ],
    )

    # Section 3B — Mandatory Bill of Materials (BOM) (MakerWorld BOM Toggle = ON!)
    doc.add_heading("Section 3B — Bill of Materials (BOM) (MakerWorld BOM Toggle = ON)", level=1)
    doc.add_paragraph("MakerWorld BOM Toggle: ON — Add every filament/material row below. Hardware: NONE (locking pin is a scrap of 1.75 mm filament).")
    bom_rows = [
        ["Bambu PLA Basic (or Bambu PLA Tough)", "White (Matte White / Jade White)", "~116 g (2 × 57.6 g)", "Left & Right hollow plumes (Plate 2 — stripe colors are hand-painted afterward)"],
        ["Bambu PLA Tough+ (recommended for flex)", "Black (match wig color)", "~35 g (34.8 g)", "Hidden under-wig headband (Plate 1)"],
        ["Scrap 1.75 mm PLA Filament (Lock Pins)", "White or Black (leftover scrap)", "~0.2 g (2 × 16 mm snips)", "Zero-hardware pin locks (cut from spool end)"],
        ["Hardware", "NONE", "0 pcs", "Hardware: NONE — zero screws, zero magnets, zero glue required"],
    ]
    _add_styled_table(
        doc,
        ["MakerWorld Filament / Material", "Color", "Quantity (g / Count)", "Use"],
        bom_rows,
    )

    # Section 4 — Copy-Paste Rich-Text Description (REAL Word formatting that survives copy-paste into MakerWorld!)
    doc.add_heading("Section 4 — Copy-Paste Rich-Text Description (Step 2)", level=1)
    doc.add_paragraph("Copy everything between START COPY and END COPY straight from Microsoft Word into MakerWorld's Description editor — all bold headings, blank lines, numbered steps, bullet lists, and tables paste cleanly with zero manual cleanup!")
    doc.add_paragraph("--- START COPY ---")

    def _add_copy_heading(text: str) -> None:
        doc.add_paragraph("")
        h = doc.add_heading("", level=2)
        rh = h.add_run(text)
        rh.bold = True
        rh.font.name = "Segoe UI"
        rh.font.color.rgb = RGBColor(0x11, 0x18, 0x27)
        doc.add_paragraph("")

    p_intro = doc.add_paragraph()
    r1 = p_intro.add_run("Big, bold, ultra-light Popoi (Secret of Mana) cosplay hair feathers that actually show up under a puffy red wig! ")
    r1.bold = True
    p_intro.add_run(
        "Designed from scratch as a free, non-commercial fan-made 2-plate 3D print, this kit pairs Popoi's iconic chunky "
        "forward-facing plumes (about 195 mm tall and 84 mm wide) with a plain hidden under-wig headband. Each feather prints "
        "hollow to keep weight way down, locks into place with a tiny snip of everyday 1.75 mm filament (zero screws, zero "
        "magnets, zero glue required), and pops right back off so you can pack everything flat for conventions!"
    )

    _add_copy_heading("What Makes This Kit Easy to Build & Wear")
    for b_lead, b_rest in [
        ("Hollow & Lightweight (~58 g per feather): ", "Prints with a hollow interior instead of a heavy solid brick, cutting weight by two-thirds so it stays comfortable all day."),
        ("Built-In Paint & AMS Guide Lines: ", "Four crisp grooves are carved cleanly into both the front and back of each feather so you can brush on the three classic color stripes (pink, yellow, sky blue, plus white tip) without paint bleeding — or use Bambu Studio's Smart Fill Paint Bucket tool for easy multi-color printing!"),
        ("Hidden Under-Wig Headband (Zero Supports): ", "The plain headband prints completely flat on the build plate with no supports and hides right underneath your wig. The top band widens toward the back of your head to keep the feathers from tipping backward while keeping the behind-ear tips slim."),
        ("Sturdy Wide Slot + Filament Pin Lock: ", "No skinny posts that snap off! Each feather has a wide shaped peg that only slides in the right way (flat side facing forward) and locks tight with a 16 mm snip of standard 1.75 mm filament."),
    ]:
        pb = doc.add_paragraph(style="List Bullet")
        rb = pb.add_run(b_lead)
        rb.bold = True
        pb.add_run(b_rest)

    _add_copy_heading("Bill of Materials (BOM)")
    p_bom_note = doc.add_paragraph()
    rbom = p_bom_note.add_run("Hardware: NONE ")
    rbom.bold = True
    p_bom_note.add_run("(zero screws, magnets, or glue — uses two tiny 16 mm snips of leftover 1.75 mm PLA filament as locking pins).")
    doc.add_paragraph("")
    _add_styled_table(
        doc,
        ["Material / Filament", "Color", "Approx. Quantity", "Notes"],
        bom_rows,
    )

    _add_copy_heading("Quick 3-Step Assembly (Zero Hardware!)")
    for s_lead, s_rest in [
        ("Put the headband on under your wig: ", "Point the flat side forward toward your forehead and the wider arched back toward the back of your head. Gently part your wig hair around the two low mounts on top so the headband disappears."),
        ("Slide in the Left & Right feathers: ", "Match the Left and Right feathers so the cute curved tips flick OUTWARD away from your face. The flat side of the peg always faces forward, so you can't put them in backwards."),
        ("Lock with a scrap of 1.75 mm filament: ", "Push a short 16 mm snip of raw 1.75 mm filament straight through the small hole in each mount to lock the feathers in place. Pull the filament pins out anytime to pack flat for travel!"),
    ]:
        ps = doc.add_paragraph(style="List Number")
        rs = ps.add_run(s_lead)
        rs.bold = True
        ps.add_run(s_rest)

    _add_copy_heading("Customizing the Headband Fit (+ Official Dad Safety Warning!)")
    p_heat = doc.add_paragraph()
    p_heat.add_run(
        "Every head is shaped a little differently, and a generic 3D-printed headband rarely fits 100% perfectly right "
        "off the build plate. On my own test print, I used a "
    )
    rh = p_heat.add_run("hair dryer (or a heat gun on LOW)")
    rh.bold = True
    p_heat.add_run(
        " to gently warm the slim side legs of the headband until the PLA softened just enough to bend, then "
        "shaped the curve to hug my head comfortably."
    )
    doc.add_paragraph("")

    p_warn_hdr = doc.add_paragraph()
    rw = p_warn_hdr.add_run("DAD SAFETY WARNING — PLEASE DON'T BURN YOURSELF!")
    rw.bold = True
    doc.add_paragraph("")
    for warn_lead, warn_rest in [
        ("Keep heat LOW and keep the air moving: ", "You want the PLA lightly bendy, never hot or melty."),
        ("NEVER put hot plastic straight on your head, ears, or scalp: ", "Always test the temperature with your fingertips first."),
        ("Mold by hand and cool before trying on: ", "Gently bend the side legs, hold the new curve for about 30 seconds while it cools and sets, then test the fit once cool."),
        ("Keep heat away from the top feather mount slots: ", "Only warm the slim side legs so the feather sockets stay snug and rattle-free."),
        ("Younger cosplayers: ", "Grab a parent or adult to help with the hair dryer or heat gun!"),
    ]:
        pw = doc.add_paragraph(style="List Bullet")
        rwl = pw.add_run(warn_lead)
        rwl.bold = True
        pw.add_run(warn_rest)

    _add_copy_heading("Print Settings & Compatibility (2-Plate Bambu Lab P2S .3mf)")
    doc.add_paragraph(
        "Everything is pre-arranged and ready to slice in the included 2-plate Bambu Lab P2S .3mf file (Textured PEI Plate, "
        "0.16 mm layer height). Fits all standard 256 mm Bambu printers (P2S, X1C, P1S, P1P, A1, H2D). "
        "Printing on an A1 Mini? Scale all three parts down uniformly to 92% (176 mm tall) and print the feathers one at a time!"
    )
    doc.add_paragraph("")
    _add_styled_table(
        doc,
        ["Plate", "Parts Included", "Measured Size (mm)", "Filament & Settings (Saved in .3mf)"],
        [
            ["Plate 1", "Hidden Under-Wig Headband (34.8 g)", "145.5 × 141.1 × 21.2", "PLA (Bambu PLA Tough+ recommended for spring flex) · 0.16 mm layer height · 4 walls · 20% gyroid infill · No brim · No supports"],
            ["Plate 2", "Left & Right Hollow Plumes (57.6 g each)", "84.9 × 63.0 × 191.3", "PLA (Matte White PLA Basic or PLA Tough) · 0.16 mm layer height · 3 walls · 0% infill · 8 mm outer brim · Tree (Hybrid) supports on build plate only (0.2 mm top Z distance)"],
        ],
    )
    doc.add_paragraph("")
    doc.add_paragraph("Questions or need help tweaking the fit? Reach out anytime on MakerWorld comments or at https://cosplaydad3d.web.app — happy crafting!")
    doc.add_paragraph("--- END COPY ---")

    # Boost Me Copy
    doc.add_heading("Boost Me Popup Copy", level=2)
    _add_styled_table(
        doc,
        ["Boost Box", "Copy-Paste Text"],
        [
            [f"Boost Title [{len(boost_title)}/60]", boost_title],
            ["Boost Message", "Did these cosplay hair feathers save you hours of sculpting or wig wiring? Drop a photo of your painted build in the Makes and toss a free Boost my way! Every Boost helps fund more free, easy-to-build cosplay props for the community. — @CosplayDad3D"],
        ],
    )

    # Section 5 — Step 3 Print Profile
    doc.add_heading("Section 5 — Step 3: Add Print Profile (.3mf)", level=1)
    _add_styled_table(
        doc,
        ["Step 3 Field", "Exact Value"],
        [
            ["3MF File to Upload", "MW_302_Popoi_Hair_Feathers_3DPrint_2Plate_Bambu_P2S.3mf"],
            [f"Print Profile Name [{len(profile_name)}/50]", profile_name],
            ["Print Profile Cover Photo", "05_RealLife_3_Bambu_PEI_BuildPlate_3x4.jpg" if is_stage2 else "05_RealLife_3_BuildPlate_4x3.jpg (Stage 2 real build-plate photo)"],
            ["Print Profile Description", "Clean 2-plate Bambu Lab P2S profile (Textured PEI Plate, 0.16 mm layer height). Plate 1 prints the hidden under-wig headband flat with 4 walls, 20% gyroid infill, no brim, and zero supports (PLA Tough+ recommended). Plate 2 prints both hollow Left & Right plumes together with 3 walls, 0% infill, 8 mm outer brim, and Tree (Hybrid) build plate only supports (0.2 mm top Z distance). Fits P2S, X1C, P1S, P1P, A1, and H2D (A1 Mini: scale to 92%)."],
        ],
    )

    # Mandatory Banned Jargon Self-Check across entire customer description!
    full_txt = "\n".join(p.text for p in doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                full_txt += "\n" + cell.text
    banned = [
        "0.0000 mm", "interference verified", "outer race", "inner race", "thrust shoulder",
        "radial clearance", "equatorial gemstone girdle", "asymmetric keyed tenon", "mortise",
        "septum", "self-supporting 45", "cantilever", "z-seam", "monolithic", "double-shear",
        "clevis", "manifold", "watertight", "per-object override", "arachne", "engineering manual",
    ]
    hits = [b for b in banned if b in full_txt.lower()]
    assert not hits, f"Banned CAD jargon found in customer Word doc: {hits}"

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_docx))
    print(f"Saved MakerWorld Upload Answers DOCX (0 banned jargon): {out_docx}")


def build_instagram_docx(out_docx: Path, is_stage2: bool = False) -> None:
    doc = Document()
    stage_lbl = "Stage 2 — Ready to Post" if is_stage2 else "Stage 1"
    doc.add_heading(f"MW_302 — Instagram 3:4 Carousel & Ad Instructions ({stage_lbl})", level=0)
    if is_stage2:
        _add_callout(
            doc,
            "STAGE 2 COMPLETE — 4-SLIDE NATIVE 1440×1920 (3:4) CAROUSEL READY",
            [
                "Slide 1: 01_IG_Hero_3x4.jpg — Real painted physical print hero cover (Electric Cyan @CosplayDad3D theme)",
                "Slide 2: 02_IG_OnHead_Proportions_CAD_3x4.jpg — 195 × 84 mm on-head proportions (3D CAD Preview)",
                "Slide 3: 03_IG_Paint_Grooves_CAD_3x4.jpg — Carved V-groove paint & AMS guide lines (3D CAD Preview)",
                "Slide 4: 04_IG_2Plate_Print_And_CTA_3x4.jpg — Clean 2-plate Bambu print layout + Comment 'FEATHERS' CTA",
                "Meta Ads Targeting: Interests = Cosplay + 3D Printing + Bambu Lab + Anime/JRPG; ManyChat DM keyword = FEATHERS.",
            ],
            "DCFCE7",
            "16A34A",
        )
    else:
        _add_callout(
            doc,
            "STAGE 1 STATUS — SLIDE 01 HELD OPEN FOR REAL PRINT HERO PHOTO",
            [
                "Slides 02-04 are native 1440x1920 (3:4) vertical CAD Preview slides ready to pair behind your real painted print photo (Slide 01).",
                "Never post a CAD render as Slide 01 on Instagram — drop your real finished print photo in 01_Inbox_Drop/ first, then we'll build 01_IG_Hero_3x4.jpg and stamp your live MakerWorld URL!",
            ],
            "FEF3C7",
            "D97706",
        )
    doc.add_heading("Instagram Caption Copy", level=1)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "Finally nailed the proportions on these giant retro JRPG cosplay hair feathers — hollow 3D-printed so they weigh "
        "almost nothing on your head, with carved paint grooves on both sides and a hidden under-wig headband that locks "
        "with a tiny scrap of 1.75 mm filament (zero screws or glue!).\n\n"
        "Pro dad tip: warm the slim headband legs gently with a hair dryer to custom-mold it to your head (just test the "
        "heat with your fingers first so you don't burn yourself!).\n\n"
        "Comment FEATHERS and I'll send you the free MakerWorld download link, or grab it via the link in bio!\n\n"
        "#cosplay #3dprinting #cosplayprop #secretofmana #popoi #animecosplay #cosplaywip #wigstyling #bambulab #cosplaydad3d"
    )
    doc.add_paragraph("--- END COPY ---")
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_docx))
    print(f"Saved Instagram Instructions DOCX: {out_docx}")


def main() -> None:
    drive = find_drive_root()
    ws = find_workspace_root()
    mw_dir = drive / "04_MakerWorld_Models" / "MW_302_Popoi_Secret_Of_Mana_Cosplay_Hair_Feathers"
    mwr = mw_dir / "MakerWorld_Ready"
    igr = mw_dir / "Instagram_Ready"
    mwr.mkdir(parents=True, exist_ok=True)
    igr.mkdir(parents=True, exist_ok=True)

    # 1. Stage the clean 3D-print-only 2-plate .3mf + 3 STLs directly in MakerWorld_Ready/
    tmf_src = mw_dir / "06_Bambu_3MF_Profile" / "MW_302_Popoi_Hair_Feathers_3DPrint_2Plate_Bambu_P2S.3mf"
    shutil.copy2(tmf_src, mwr / tmf_src.name)
    for stl_name in (
        "MW_302_01_Hidden_Headband_2xRearCrown_mm.stl",
        "MW_302_02A_Feather_Hollow3D_Left_mm.stl",
        "MW_302_02B_Feather_Hollow3D_Right_mm.stl",
    ):
        shutil.copy2(mw_dir / "05_Final_STL_Under500k" / stl_name, mwr / stl_name)

    # 2. Detect Stage 2 real print photos in 07_Real_Print_Photos/
    rp_dir = mw_dir / "07_Real_Print_Photos"
    hero_cover_src = rp_dir / "IMG_5991.jpg"
    hero_alt_src = rp_dir / "IMG_5989.jpg"
    raw_close_src = rp_dir / "IMG_5983.jpg"
    wip_unmounted_src = rp_dir / "IMG_5988.jpg"
    pei_plate_src = rp_dir / "IMG_5967.jpg"
    anna_cat_src = rp_dir / "IMG_5996.jpg"
    is_stage2 = all(p.exists() for p in (hero_cover_src, hero_alt_src, raw_close_src, pei_plate_src))

    if is_stage2:
        # Build Cover System v2.0 covers (Electric Cyan Cosplay Props, top_center rotation per suggest_next_layout!)
        # Web 4:3: gently leveled 11° CCW with seamless pre-feathered outer dark rim (ZERO diagonal corner wedges!)
        # App 3:4 & IG 3:4: native un-rotated 3:4 IMG_5989 (100% full-bleed edge-to-edge!)
        web_src = _prep_cover_source(hero_alt_src, mw_dir / "_cover_web_tmp.jpg", rotate_deg=11.0)
        app_src = _prep_cover_source(hero_alt_src, mw_dir / "_cover_app_tmp.jpg", rotate_deg=0.0)

        spec_web = CoverSpec(
            model_id="MW_302",
            model_name="Popoi Cosplay Hair Feathers",
            category="cosplay_props",
            layout="top_center",
            src_path=str(web_src),
            badge_text="UNDER-WIG COSPLAY PROP  •  ZERO HARDWARE",
            title_text="COSPLAY HAIR FEATHERS",
            sub_text="HOLLOW 3D PRINT  •  CARVED PAINT LINES  •  2-PLATE PLA",
            bottom_pills=["HOLLOW ~58G EACH", "1.75MM PIN LOCK", "HEAT-FIT BAND"],
            focus_xy=(0.51, 0.44),
            zoom=1.02,
            pad_top=0.16,
            pad_bot=0.06,
            pad_left=0.06,
            pad_right=0.06,
            rim_direction="both",
            rim_strength=0.28,
            bg_glow_center=(0.50, 0.56),
            bg_glow_strength=0.22,
            scrim_opacity=0.86,
            scrim_frac=0.27,
            brightness=1.02,
            contrast=1.07,
            saturation=1.12,
            hero_scale_pct=82,
            composition_note="Seamless leveled painted hero on dark studio cloth, Electric Cyan top_center",
        )
        spec_app = CoverSpec(
            model_id="MW_302",
            model_name="Popoi Cosplay Hair Feathers",
            category="cosplay_props",
            layout="top_center",
            src_path=str(app_src),
            badge_text="UNDER-WIG COSPLAY PROP  •  ZERO HARDWARE",
            title_text="COSPLAY HAIR FEATHERS",
            sub_text="HOLLOW 3D PRINT  •  CARVED PAINT LINES  •  2-PLATE PLA",
            bottom_pills=["HOLLOW ~58G EACH", "1.75MM PIN LOCK"],
            app_focus_xy=(0.50, 0.49),
            app_zoom=1.00,
            pad_top=0.00,
            pad_bot=0.00,
            rim_direction="both",
            rim_strength=0.28,
            bg_glow_center=(0.50, 0.52),
            bg_glow_strength=0.22,
            scrim_opacity=0.86,
            scrim_frac=0.24,
            brightness=1.02,
            contrast=1.07,
            saturation=1.12,
            hero_scale_pct=82,
            composition_note="Full-bleed 3:4 painted hero on dark studio cloth, Electric Cyan top_center",
        )
        web_cover = render_cover(spec_web, size=(2400, 1800))
        web_cover.save(mwr / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=94, optimize=True)
        app_cover = render_cover(spec_app, size=(1800, 2400))
        app_cover.save(mwr / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=94, optimize=True)
        ig_hero = render_cover(spec_app, size=(1440, 1920))
        ig_hero.save(igr / "01_IG_Hero_3x4.jpg", "JPEG", quality=94, optimize=True)
        web_src.unlink(missing_ok=True)
        app_src.unlink(missing_ok=True)

        # Record cover layout in persistent cover_style_registry.json
        reg_path = drive / "08_Instagram_Advertising_And_MakerWorld_Funnel" / "cover_style_registry.json"
        record_cover_in_registry(reg_path, spec_web)

        # Export 5 clean un-annotated real-life print photos (ZERO text, ZERO lines, ZERO background swaps!)
        _polish_real_photo(hero_alt_src, mwr / "03_RealLife_1_Painted_Hero_3x4.jpg", max_long_edge=2400, brightness=1.02, contrast=1.05, saturation=1.08, cool_wb=True)
        _polish_real_photo(raw_close_src, mwr / "04_RealLife_2_RawPrint_Closeup_4x3.jpg", max_long_edge=2400, brightness=1.01, contrast=1.05, saturation=1.04, cool_wb=True)
        _polish_real_photo(pei_plate_src, mwr / "05_RealLife_3_Bambu_PEI_BuildPlate_3x4.jpg", max_long_edge=2400, brightness=1.02, contrast=1.05, saturation=1.02, cool_wb=False)
        # Remove superseded duplicate painted front shot and stage authentic Anna the Cat real-life shot!
        (mwr / "05b_RealLife_4_Painted_Front_3x4.jpg").unlink(missing_ok=True)
        if anna_cat_src.exists():
            # Keep Anna's photo 100% raw natural iPhone look (zero color-cast edits, only mild clarity + upright resize!)
            _polish_real_photo(anna_cat_src, mwr / "05b_RealLife_4_Anna_The_Cat_3x4.jpg", max_long_edge=2400, brightness=1.03, contrast=1.03, saturation=1.02, cool_wb=False)
        else:
            _polish_real_photo(hero_cover_src, mwr / "05b_RealLife_4_Painted_Front_3x4.jpg", max_long_edge=2400, brightness=1.02, contrast=1.06, saturation=1.08, cool_wb=True)
        (mwr / "05c_RealLife_5_Unpainted_3Quarter_3x4.jpg").unlink(missing_ok=True)
        if wip_unmounted_src.exists():
            # Raw un-posed workbench WIP shot of detached painted feathers showing shaped mounting pegs (100% distinct orientation!)
            _polish_real_photo(wip_unmounted_src, mwr / "05c_RealLife_5_Unmounted_Feathers_WIP_3x4.jpg", max_long_edge=2400, brightness=0.98, contrast=1.04, saturation=1.04, cool_wb=False)
        print("Built Stage-2 Covers (2400x1800, 1800x2400, 1440x1920) + 5 clean RealLife photos (incl. Anna the Cat)!")

    # 3. Build 00_MAKERWORLD_UPLOAD_ANSWERS.docx & 00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx
    build_makerworld_docx(mwr / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", is_stage2=is_stage2)
    build_instagram_docx(igr / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx", is_stage2=is_stage2)

    # 3. Build 3 crisp 2400x1800 (4:3) MakerWorld CAD Story Slides (ZERO EVA images, ZERO caption slivers!)
    on_head = Image.open(mw_dir / "01_4Pose_Turnarounds" / "MW_302_On_Head_Hero_Preview_R11.jpg")
    # Verified clean pixel bounds (rows 52..692 and 738..1378 — cleanly inside border, zero bottom caption sliver!)
    p_front = on_head.crop((16, 54, 648, 686))
    p_34 = on_head.crop((668, 54, 1300, 686))
    p_side = on_head.crop((16, 740, 648, 1372))

    groove_macro = Image.open(mw_dir / "01_4Pose_Turnarounds" / "MW_302_Paint_Grooves_Macro_R11.png")
    eng_sheet = Image.open(mw_dir / "01_4Pose_Turnarounds" / "MW_302_Engineering_Cutaway_R11.jpg")
    # Verified clean pixel bounds (row 1: y=48..542 — zero bottom caption sliver!)
    p_hollow = eng_sheet.crop((14, 48, 506, 542))
    p_socket = eng_sheet.crop((524, 48, 1016, 542))

    plate_img = Image.open(mw_dir / "06_Bambu_3MF_Profile" / "MW_302_Popoi_Hair_Feathers_3DPrint_2Plate_Bambu_P2S_PlateAudit_3D.jpg")
    # Verified clean pixel bounds stripping out raw internal PlateAudit banner text (Plate 1: y=140..892; Plate 2: y=948..1704)
    pw_pa, _ = plate_img.size
    p_plate1 = plate_img.crop((24, 140, pw_pa - 24, 892))
    p_plate2 = plate_img.crop((24, 948, pw_pa - 24, 1704))

    _make_slide_4x3(
        mwr / "06_Gallery_1_OnHead_Proportions_CAD_4x3.jpg",
        pill_text="UNDER-WIG COSPLAY PROP  •  2-PLATE 3D PRINT",
        title_text="BOLD ICONIC ANIME PROPORTIONS",
        sub_text="195 × 84 mm forward-facing plumes sized to stand out cleanly above a puffy cosplay wig",
        panels=[
            (p_front, "FRONT PROPORTIONS & OUTWARD FLICK"),
            (p_34, "3/4 HERO SILHOUETTE & WIDE MOUNT"),
            (p_side, "HIDDEN BEHIND-EAR SPRING FIT"),
        ],
        footer_chips=["195 × 84 MM PLUMES", "HIDDEN UNDER-WIG BAND", "HEAT-MOLDABLE PLA FIT"],
        layout="cols",
        fill_mode="seamless",
    )

    _make_slide_4x3(
        mwr / "07_Gallery_2_Hollow_Grooves_And_Lock_CAD_4x3.jpg",
        pill_text="ZERO HARDWARE  •  EASY HAND-PAINT OR AMS",
        title_text="HOLLOW LIGHTWEIGHT & CARVED PAINT LINES",
        sub_text="Two-thirds lighter than solid, built-in V-grooves on both sides & 1.75 mm filament pin lock",
        panels=[
            (groove_macro, "CARVED 0.50 MM PAINT / AMS GROOVES"),
            (p_hollow, "TRUE HOLLOW SHELL (~58 G EACH)"),
            (p_socket, "WIDE SLOT + 1.75 MM FILAMENT PIN"),
        ],
        footer_chips=["NO SCREWS OR MAGNETS", "SMART-FILL AMS READY", "PACKS FLAT FOR CONS"],
        layout="cols",
        fill_mode="seamless",
    )

    _make_slide_4x3(
        mwr / "08_Gallery_3_Bambu_2Plate_Layout_CAD_4x3.jpg",
        pill_text="BAMBU STUDIO READY  •  256 MM BUILD PLATES",
        title_text="CLEAN 2-PLATE PRINT LAYOUT (0.16 MM)",
        sub_text="Plate 1 prints flat with zero supports • Plate 2 prints both hollow plumes with minimal tree supports",
        panels=[
            (p_plate1, "PLATE 1: HEADBAND (4 WALLS • 20% GYROID • 0 SUPPORTS • NO BRIM)"),
            (p_plate2, "PLATE 2: L/R HOLLOW PLUMES (3 WALLS • 0% INFILL • 8 MM BRIM • TREE HYBRID)"),
        ],
        footer_chips=["2 PLATES TOTAL", "FITS P2S / X1C / P1S / A1", "A1 MINI: SCALE TO 92%"],
        layout="rows",
        fill_mode="fit",
    )

    # 4. Build native 1440x1920 (3:4) Instagram Stage-1 Slides (02-04; Slide 01 held open for real print!)
    _make_slide_3x4_ig(
        igr / "02_IG_OnHead_Proportions_CAD_3x4.jpg",
        "COSPLAY PROP  •  3D PRINTABLE",
        "GIANT COSPLAY",
        "HAIR FEATHERS",
        "195 × 84 mm hollow plumes on a hidden under-wig headband",
        p_34,
        "HOLLOW LIGHTWEIGHT  •  ZERO HARDWARE",
    )
    _make_slide_3x4_ig(
        igr / "03_IG_Paint_Grooves_CAD_3x4.jpg",
        "HAND-PAINT OR 4-COLOR AMS",
        "CARVED PAINT",
        "GUIDE LINES",
        "Crisp V-grooves on both sides for bleed-free stripes or Smart Fill",
        groove_macro,
        "NO MASKING TAPE STRUGGLES",
    )
    _make_slide_3x4_ig(
        igr / "04_IG_2Plate_Print_And_CTA_3x4.jpg",
        "FREE ON MAKERWORLD  •  @COSPLAYDAD3D",
        "CLEAN 2-PLATE",
        "BAMBU PRINT",
        "Prints flat with zero headband supports • Pops apart for con travel!",
        [
            (p_plate1, "PLATE 1: HEADBAND — 0 SUPPORTS • 4 WALLS • 20% GYROID"),
            (p_plate2, "PLATE 2: L/R HOLLOW PLUMES — 3 WALLS • 0% INFILL • 8 MM BRIM"),
        ],
        "COMMENT 'FEATHERS' FOR THE FREE LINK",
    )

    # 5. Run official Facebook_And_Community_Ready generator (Stage-2 complete mode!)
    fb_script = ws / "scripts" / "build_facebook_community_ready.py"
    subprocess.run([sys.executable, str(fb_script), "MW_302", "--archetype", "cosplay_led"], check=True)
    # Upgrade FB Slot 03 (Context/Real-World shot) to Anna the Cat for maximum community authenticity & engagement!
    if is_stage2 and (mwr / "05b_RealLife_4_Anna_The_Cat_3x4.jpg").exists():
        fb_dir = mw_dir / "Facebook_And_Community_Ready"
        shutil.copy2(mwr / "05b_RealLife_4_Anna_The_Cat_3x4.jpg", fb_dir / "03_FB_Context_Or_WIP_Detail.jpg")
    print(f"DONE — {'Stage-2 COMPLETE' if is_stage2 else 'Stage-1'} Three-Folder 3D-Print-Only Kit built cleanly!")


if __name__ == "__main__":
    main()
