#!/usr/bin/env python3
"""
Builds complete, self-contained Three-Folder distribution packages
(`MakerWorld_Ready/`, `Instagram_Ready/`, plus `Facebook_And_Community_Ready/`)
for the first 3 Bronze-Finished Shelf-Edge Companions:
  - MW_74_Baby_Dragon_Nest_In_Book
  - MW_78_Laying_On_Back_Book_Baby_Dragon
  - MW_91_Curled_Tentacle_Shelf_Octopus

Supports `--series-name "Shelf-Edge Companions"` so all 3 packages share
unified collectible series branding while remaining separate print uploads.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import docx
from docx.shared import Pt, RGBColor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR.parent))
from path_config import find_drive_root  # noqa: E402

DRIVE_ROOT = find_drive_root()
MW_MODELS_DIR = DRIVE_ROOT / "04_MakerWorld_Models"
FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"


def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def fit_crop(
    im: Image.Image,
    tw: int,
    th: int,
    focus_xy: tuple[float, float] = (0.5, 0.52),
    zoom: float = 1.0,
) -> Image.Image:
    w, h = im.size
    tr = tw / th
    sr = w / h
    if sr > tr:
        ch = h / zoom
        cw = ch * tr
    else:
        cw = w / zoom
        ch = cw / tr
    cx, cy = focus_xy[0] * w, focus_xy[1] * h
    x0 = int(round(np.clip(cx - cw / 2, 0, w - cw)))
    y0 = int(round(np.clip(cy - ch / 2, 0, h - ch)))
    return im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize(
        (tw, th), Image.Resampling.LANCZOS
    )


def pad_top_dark_velvet(
    im: Image.Image,
    pad_frac: float = 0.12,
    top_rgb: tuple[int, int, int] = (7, 9, 13),
) -> Image.Image:
    return pad_dark_velvet_4side(im, top_frac=pad_frac, bot_frac=0.0, side_frac=0.0, bg_rgb=top_rgb)


def pad_dark_velvet_4side(
    im: Image.Image,
    top_frac: float = 0.12,
    bot_frac: float = 0.0,
    side_frac: float = 0.0,
    bg_rgb: tuple[int, int, int] = (8, 10, 14),
) -> Image.Image:
    w, h = im.size
    pt = int(round(h * top_frac))
    pb = int(round(h * bot_frac))
    ps = int(round(w * side_frac))
    out = Image.new("RGB", (w + 2 * ps, h + pt + pb), bg_rgb)
    out.paste(im, (ps, pt))
    arr = np.asarray(out, dtype=np.float32).copy()
    bg = np.array(bg_rgb, dtype=np.float32)

    if pt > 0:
        band = max(14, int(h * 0.065))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            arr[pt + dy] = bg * (1.0 - t) + arr[pt + dy] * t
    if pb > 0:
        band = max(14, int(h * 0.065))
        for dy in range(band):
            t = dy / float(band)
            t = t * t * (3.0 - 2.0 * t)
            y = pt + h - 1 - dy
            arr[y] = bg * (1.0 - t) + arr[y] * t
    if ps > 0:
        band_x = max(16, int(w * 0.055))
        for dx in range(band_x):
            t = dx / float(band_x)
            t = t * t * (3.0 - 2.0 * t)
            arr[:, ps + dx] = bg * (1.0 - t) + arr[:, ps + dx] * t
            rx = ps + w - 1 - dx
            arr[:, rx] = bg * (1.0 - t) + arr[:, rx] * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_top_scrim(im: Image.Image, frac: float = 0.31, opacity: float = 0.90) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((frac - yy) / (frac * 0.58), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[10.0, 13.0, 18.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_bottom_scrim(im: Image.Image, start_frac: float = 0.84, opacity: float = 0.82) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((yy - start_frac) / (1.0 - start_frac), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[9.0, 12.0, 17.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def draw_header_and_pills(
    im: Image.Image,
    badge_text: str,
    title_text: str,
    sub_text: str,
    bottom_pills: list[str] | None = None,
    top_scrim_frac: float = 0.30,
) -> Image.Image:
    canvas = apply_top_scrim(im, frac=top_scrim_frac, opacity=0.90)
    if bottom_pills:
        canvas = apply_bottom_scrim(canvas, start_frac=0.84, opacity=0.82)
    canvas = canvas.convert("RGBA")
    w, h = canvas.size
    portrait = h > w

    badge_sz = 40 if not portrait else 36
    title_sz = 138 if not portrait else 112
    sub_sz = 58 if not portrait else 45

    f_badge = load_din(badge_sz, 700, 85)
    f_title = load_din(title_sz, 700, 84)
    f_sub = load_din(sub_sz, 700, 84)

    while (f_badge.getbbox(badge_text)[2] - f_badge.getbbox(badge_text)[0]) > w * 0.86 and badge_sz > 24:
        badge_sz -= 2
        f_badge = load_din(badge_sz, 700, 85)
    while (f_title.getbbox(title_text)[2] - f_title.getbbox(title_text)[0]) > w * 0.885 and title_sz > 58:
        title_sz -= 3
        f_title = load_din(title_sz, 700, 84)
    while (f_sub.getbbox(sub_text)[2] - f_sub.getbbox(sub_text)[0]) > w * 0.885 and sub_sz > 30:
        sub_sz -= 2
        f_sub = load_din(sub_sz, 700, 84)

    y_top = int(h * (0.044 if not portrait else 0.052))
    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    px_pad, py_pad = int(badge_sz * 0.68), int(badge_sz * 0.32)
    pw, ph = bw + 2 * px_pad, bh + 2 * py_pad
    px0 = (w - pw) // 2

    tb = f_title.getbbox(title_text)
    tw = tb[2] - tb[0]
    tx = (w - tw) // 2 - tb[0]
    ty = y_top + ph + int(h * 0.017) - tb[1]

    sb = f_sub.getbbox(sub_text)
    sw = sb[2] - sb[0]
    sx = (w - sw) // 2 - sb[0]
    sy = ty + tb[3] + int(h * 0.014) - sb[1]

    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([px0, y_top + 6, px0 + pw, y_top + ph + 6], radius=ph // 2, fill=(0, 0, 0, 160))
    sd.text((tx, ty + 7), title_text, font=f_title, fill=(0, 0, 0, 195))
    sd.text((sx, sy + 5), sub_text, font=f_sub, fill=(0, 0, 0, 175))
    sh = sh.filter(ImageFilter.GaussianBlur(8))
    canvas = Image.alpha_composite(canvas, sh)

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([px0, y_top, px0 + pw, y_top + ph], radius=ph // 2, fill=(20, 202, 118, 255))
    od.text((px0 + px_pad - bb[0], y_top + py_pad - bb[1]), badge_text, font=f_badge, fill=(7, 24, 15, 255))
    od.text((tx, ty), title_text, font=f_title, fill=(250, 252, 255, 255))
    od.text((sx, sy), sub_text, font=f_sub, fill=(232, 179, 86, 255))

    if bottom_pills:
        p_sz = 32 if not portrait else 27
        f_p = load_din(p_sz, 700, 86)
        gap = 16
        bpad_x, bpad_y = 22, 11
        items = []
        for txt in bottom_pills:
            b = f_p.getbbox(txt)
            items.append((txt, b, (b[2] - b[0]) + 2 * bpad_x, (b[3] - b[1]) + 2 * bpad_y))
        tot_w = sum(x[2] for x in items) + gap * (len(items) - 1)
        while tot_w > w * 0.91 and p_sz > 20:
            p_sz -= 2
            f_p = load_din(p_sz, 700, 86)
            bpad_x, bpad_y = max(14, bpad_x - 2), max(8, bpad_y - 1)
            items = []
            for txt in bottom_pills:
                b = f_p.getbbox(txt)
                items.append((txt, b, (b[2] - b[0]) + 2 * bpad_x, (b[3] - b[1]) + 2 * bpad_y))
            tot_w = sum(x[2] for x in items) + gap * (len(items) - 1)
        cx = (w - tot_w) // 2
        by0 = int(h * 0.942) - items[0][3]
        for txt, b, bw_i, bh_i in items:
            od.rounded_rectangle(
                [cx, by0, cx + bw_i, by0 + bh_i],
                radius=bh_i // 2,
                fill=(13, 18, 25, 238),
                outline=(232, 179, 86, 205),
                width=3,
            )
            od.text((cx + bpad_x - b[0], by0 + bpad_y - b[1]), txt, font=f_p, fill=(245, 249, 255, 255))
            cx += bw_i + gap

    return Image.alpha_composite(canvas, ov).convert("RGB")


def build_callout_slide(
    hero_path: Path,
    series_upper: str,
    title_text: str,
    sub_text: str,
    callouts: list[tuple[str, float, tuple[float, float], str, str, tuple[int, int, int]]],
    bottom_pills: list[str],
    focus_xy: tuple[float, float] = (0.50, 0.50),
    zoom: float = 1.0,
    pad_4side: tuple[float, float, float] = (0.12, 0.0, 0.0),
) -> Image.Image:
    raw = Image.open(hero_path).convert("RGB")
    padded = pad_dark_velvet_4side(raw, top_frac=pad_4side[0], bot_frac=pad_4side[1], side_frac=pad_4side[2])
    base = fit_crop(padded, 2400, 1800, focus_xy=focus_xy, zoom=max(1.0, zoom))
    base = draw_header_and_pills(
        base,
        badge_text=f"{series_upper}  •  ENGINEERED SHELF FIT",
        title_text=title_text,
        sub_text=sub_text,
        bottom_pills=bottom_pills,
    )

    canvas = base.convert("RGBA")
    w, h = canvas.size
    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_head = load_din(32, 700, 85)
    f_sub = load_din(23, 600, 86)

    pill_w = 500
    pill_h = 108
    for side, py_f, (tx_f, ty_f), c_title, c_sub, acc in callouts:
        py_c = int(py_f * h)
        py0 = py_c - pill_h // 2
        px0 = int(w * 0.038) if side == "L" else int(w - w * 0.038 - pill_w)
        px1 = px0 + pill_w
        py1 = py0 + pill_h

        tx, ty = int(tx_f * w), int(ty_f * h)
        anchor_x = px1 if side == "L" else px0
        elbow_x = anchor_x + (48 if side == "L" else -48)

        ld.line([(anchor_x, py_c), (elbow_x, py_c), (tx, ty)], fill=(*acc, 245), width=5)
        ld.ellipse([tx - 14, ty - 14, tx + 14, ty + 14], fill=(10, 14, 20, 220), outline=(*acc, 255), width=4)
        ld.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=(250, 252, 255, 255))

        pd.rounded_rectangle(
            [px0, py0, px1, py1],
            radius=22,
            fill=(13, 17, 23, 244),
            outline=(*acc, 235),
            width=3,
        )
        pd.text((px0 + 22, py0 + 18), c_title, font=f_head, fill=(248, 251, 255, 255))
        pd.text((px0 + 22, py0 + 62), c_sub, font=f_sub, fill=(205, 214, 226, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def build_finish_comparison_slide(
    left_path: Path,
    right_path: Path,
    series_upper: str,
    left_label: str = "LEFT: RAW PLA + ORGANIC TREE SUPPORTS",
    right_label: str = "RIGHT: ANTIQUE BRONZE PAINT FINISH",
    right_pad_4side: tuple[float, float, float] = (0.06, 0.06, 0.0),
) -> Image.Image:
    l_raw = ImageOps.exif_transpose(Image.open(left_path)).convert("RGB")
    r_raw = ImageOps.exif_transpose(Image.open(right_path)).convert("RGB")
    if any(v > 0 for v in right_pad_4side):
        r_raw = pad_dark_velvet_4side(r_raw, *right_pad_4side)
    left_im = ImageEnhance.Contrast(fit_crop(l_raw, 1188, 1450, focus_xy=(0.50, 0.54), zoom=1.0)).enhance(1.05)
    right_im = ImageEnhance.Contrast(fit_crop(r_raw, 1188, 1450, focus_xy=(0.50, 0.52), zoom=1.02)).enhance(1.05)

    comp = Image.new("RGB", (2400, 1800), (10, 13, 18))
    comp.paste(left_im, (0, 350))
    comp.paste(right_im, (1212, 350))

    comp = draw_header_and_pills(
        comp,
        badge_text=f"{series_upper}  •  1-PIECE EASY BAMBU PRINT",
        title_text="OFF THE BUILD PLATE  ->  ANTIQUE BRONZE",
        sub_text="TREE SUPPORTS POP CLEANLY OFF  •  STUNNING RAW, SILK PLA, OR PAINTED",
        bottom_pills=[left_label, right_label],
    )
    return comp


def build_bookshelf_showcase_4x3(
    bookshelf_path: Path,
    series_upper: str,
    title_text: str,
    sub_text: str,
) -> Image.Image:
    raw = ImageOps.exif_transpose(Image.open(bookshelf_path)).convert("RGB")
    base = fit_crop(raw, 2400, 1800, focus_xy=(0.50, 0.54), zoom=1.0)
    return draw_header_and_pills(
        base,
        badge_text=f"{series_upper}  •  BOOKSHELF STYLING PREVIEW",
        title_text=title_text,
        sub_text=sub_text,
        bottom_pills=["STYLING CONCEPT  •  SEE REAL PRINTS IN GALLERY", "PLANAR 0.00MM-WOBBLE BASE"],
        top_scrim_frac=0.28,
    )


def build_ig_cta_slide(
    hero_path: Path,
    series_upper: str,
    cta_headline: str,
    model_sub: str,
    inset_pad_4side: tuple[float, float, float] = (0.0, 0.0, 0.0),
    inset_zoom: float = 1.15,
) -> Image.Image:
    bg = Image.open(hero_path).convert("RGB").filter(ImageFilter.GaussianBlur(14))
    bg = ImageEnhance.Brightness(bg).enhance(0.36)
    bg = fit_crop(bg, 1440, 1800)
    fg = Image.open(hero_path).convert("RGB")
    if any(v > 0 for v in inset_pad_4side):
        fg = pad_dark_velvet_4side(fg, *inset_pad_4side)
    fg_crop = fit_crop(fg, 860, 860, focus_xy=(0.50, 0.52), zoom=inset_zoom)

    canvas = bg.convert("RGBA")
    w, h = canvas.size

    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    bx0, by0 = (w - 860) // 2, 415
    cd.rounded_rectangle([bx0 - 8, by0 - 8, bx0 + 868, by0 + 868], radius=48, fill=(20, 202, 118, 255))

    mask = Image.new("L", (860, 860), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 860, 860], radius=42, fill=255)
    canvas.alpha_composite(card)
    canvas.paste(fg_crop, (bx0, by0), mask)

    f_top = load_din(40, 700, 85)
    f_big = load_din(88, 700, 84)
    f_mid = load_din(48, 700, 85)
    f_cta = load_din(52, 700, 85)
    f_sub = load_din(36, 600, 86)

    d = ImageDraw.Draw(canvas)

    def center_txt(y: int, txt: str, font: ImageFont.FreeTypeFont, fill: tuple[int, int, int, int]) -> None:
        b = font.getbbox(txt)
        tw = b[2] - b[0]
        d.text(((w - tw) // 2 - b[0], y - b[1]), txt, font=font, fill=fill)

    center_txt(90, f"{series_upper}  •  FREE STL + .3MF", f_top, (20, 202, 118, 255))
    center_txt(162, cta_headline, f_big, (250, 252, 255, 255))
    center_txt(278, model_sub, f_mid, (232, 179, 86, 255))

    pw, ph = 1140, 134
    px0, py0 = (w - pw) // 2, 1365
    d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(20, 202, 118, 255))
    cta_txt = "DOWNLOAD FREE ON MAKERWORLD"
    cb = f_cta.getbbox(cta_txt)
    d.text(((w - (cb[2] - cb[0])) // 2 - cb[0], py0 + 38 - cb[1]), cta_txt, font=f_cta, fill=(7, 24, 15, 255))

    center_txt(1552, 'Search "@CosplayDad3D" or Tap Link in Bio!', f_mid, (250, 252, 255, 255))
    center_txt(1638, "Collect All Dragons, Critters & Shelf Sitters  •  1-Piece Print", f_sub, (190, 202, 218, 255))
    return canvas.convert("RGB")


def encode_spin_gif(mp4_path: Path, gif_out: Path) -> None:
    vf = "fps=12,scale=640:480:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3"
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        "0.5",
        "-t",
        "9.0",
        "-i",
        str(mp4_path),
        "-vf",
        vf,
        "-loop",
        "0",
        str(gif_out),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def write_makerworld_docx(out_path: Path, cfg: dict[str, Any], series_name: str, series_tag: str) -> None:
    titles: list[str] = cfg["mw_titles"]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"

    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    h1 = doc.add_heading(f"{cfg['code']} — MakerWorld Copy-Paste Upload Guide ({series_name})", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 124, 65)

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "Everything you need is right inside this single MakerWorld_Ready/ folder — "
        "you do NOT need to hunt in any other folder! Open MakerWorld Upload and go top-to-bottom:"
    ).bold = True

    doc.add_heading("Section 1 — Top Upload & Raw Model File", level=2)
    b1 = [
        ("Model Type Radio:", " Original"),
        ("Drag Into Raw Model Files:", f" {cfg['stl_name']}  (right inside this folder!)"),
        ("1-Line File Note:", f" {cfg['stl_note']}"),
        ("Does this model include a Laser & Cut model?:", " No"),
    ]
    for k, v in b1:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 2 — Exact File-by-File Image Upload Map (All In This Folder)", level=2)
    map_rows = [
        (
            "* Web/App cover 4:3 (Pick EITHER — Dark Studio OR Bookshelf!)",
            "01_Cover_Web_4x3_2400x1800.jpg   [100% Unedited Dark Studio Velvet Cover]\n"
            "OR  01b_Cover_Web_Bookshelf_4x3_2400x1800.jpg   [FDM-Layer-Preserving Bookshelf Cover]",
        ),
        (
            "App cover 3:4 (Bambu Handy — match your 01 / 01b choice)",
            "02_Cover_App_3x4_1800x2400.jpg   [Dark Studio Velvet 3:4]\n"
            "OR  02b_Cover_App_Bookshelf_3x4_1800x2400.jpg   [FDM-Layer-Preserving Bookshelf 3:4]",
        ),
        (
            "* Real life photos (Select ALL 3 — 100% unedited camera photos, zero text, zero bg swap!)",
            "03_RealLife_1_Bronze_Studio_Hero_4x3.jpg\n"
            "04_RealLife_2_Bronze_Detail_Angle_4x3.jpg\n"
            "05_RealLife_3_Bambu_PEI_BuildPlate.jpg",
        ),
        (
            "Model Pictures (Public Swipe Carousel — Select in this exact order so Bookshelf is Image #2!)",
            "03_RealLife_1_Bronze_Studio_Hero_4x3.jpg\n"
            "06_Gallery_1_Bookshelf_Display_Idea_4x3.jpg   (or clean text-free 06b_Gallery_1b_Bookshelf_Clean_4x3.jpg!)\n"
            "07_Gallery_2_Feature_Callouts_4x3.jpg\n"
            "08_Gallery_3_Raw_PLA_To_Bronze_Showcase_4x3.jpg\n"
            "04_RealLife_2_Bronze_Detail_Angle_4x3.jpg\n"
            "09_Gallery_4_CAD_4View_And_Fit_Verify_4x3.jpg\n"
            "10_Gallery_5_360_Turntable_Spin.gif",
        ),
    ]
    tbl_map = doc.add_table(rows=1, cols=2)
    tbl_map.style = "Table Grid"
    tbl_map.rows[0].cells[0].text = "MakerWorld Upload Slot"
    tbl_map.rows[0].cells[1].text = "Exact File(s) in MakerWorld_Ready/"
    for c in tbl_map.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for slot, fn in map_rows:
        row = tbl_map.add_row().cells
        row[0].text = slot
        row[1].text = fn

    doc.add_heading("Section 3 — Model Name, Category, Series Collection & IP-Safe Tags", level=2)
    p_t = doc.add_paragraph()
    p_t.add_run("* Model Name (Pick 1 — all verified <= 50 chars):").bold = True
    for idx, t in enumerate(titles, 1):
        rec = "  [RECOMMENDED]" if idx == 1 else ""
        doc.add_paragraph(f"{t}   [{len(t)}/50 chars]{rec}", style="List Bullet")

    all_tags = f"{cfg['tags']}, {series_tag}, bookshelfbuddies, cosplaydad3d"
    meta_items = [
        ("* Category:", f" {cfg['category']}"),
        (
            "MakerWorld Collection Tie-In:",
            f" Add this upload to your public MakerWorld Collection named '{series_name} — Bookshelf Sitters & Nooks' "
            "so MakerWorld automatically shows a 'Part of Collection' carousel linking all your animals & dragons!",
        ),
        ("Tags (Copy-paste comma-separated — 100% IP-safe):", f" {all_tags}"),
        (
            "* License (Standard Digital File License — all 4 radios):",
            " No  /  No  /  No  /  No  (CRITICAL: set 'Only Bambu Handy?' to NO so PC Bambu Studio users can slice!)",
        ),
        (
            "* Visibility:",
            " Public",
        ),
        (
            "IMPORTANT — ZERO-TROUBLE MAKERWORLD COMPLIANCE (Covers, Gallery & Tripo/AIGC Rule):",
            " 1) Main Covers: Pick 01_/02_ (100% Unedited Dark Studio Camera Photo) OR 01b_/02b_ (FDM-Layer-Preserving "
            "Bookshelf Cover — retains authentic 0.16mm FDM layer ridges & bronze paint texture!).  "
            "2) Real Life Photos (03_-05_) & Step 3 Print Profile Cover (05_) are 100% un-composited genuine camera photos.  "
            "3) Model Pictures Carousel (#2/#3 slide): Use 06_ (badged bookshelf slide) or 06b_ (clean text-free bookshelf slide).  "
            "4) Leave 'Join Exclusive Model Program' UNCHECKED / OFF (MakerWorld excludes AI-assisted/Tripo base meshes from "
            "Exclusive; standard Public uploads still earn 100% normal download & Boost points with zero clawback risk!).  "
            "5) If MakerWorld shows the 'AI-Generated (AIGC)' toggle, check YES.",
        ),
    ]
    for k, v in meta_items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 4 — Rich-Text Description (Copy Everything Between START & END)", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading(cfg["desc_heading"], level=2)
    p_lead = doc.add_paragraph(cfg["desc_lead"])
    p_lead.runs[0].font.size = Pt(11)

    doc.add_heading("Engineered Shelf Fit & Sculpt Highlights", level=3)
    for bk, bv in cfg["desc_bullets"]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(bk).bold = True
        p.add_run(bv)

    doc.add_heading("How to Achieve the Antique Cast-Bronze Library Finish (Optional)", level=3)
    p_fin = doc.add_paragraph(
        "Prints super clean straight off the plate in Matte Bone/Ivory, Marble, Wood, or Silk Bronze PLA! "
        "For the cast-bronze statue finish shown in the photos: spray 1 thin coat of flat black primer, "
        "then mist warm satin/antique metallic bronze from a 45-degree top angle (or lightly rub antique gold wax "
        "across the raised relief) so dark shadows stay locked inside every crevice."
    )
    p_fin.runs[0].font.size = Pt(11)

    doc.add_heading("Recommended Bambu Studio Print Settings", level=3)
    spec_rows = [
        ("Printer / Plate", cfg["printers"]),
        ("Layer Height", "0.16 mm High Quality (Variable Layer Height optional on top details)"),
        ("Wall Loops", "3 walls"),
        ("Infill", "10% – 12% Gyroid"),
        ("Supports", "Organic Tree Supports — Auto, Touching Buildplate Only (0.20 mm Top Z-distance)"),
        ("Filament Ideas", "Matte Ivory + Satin Bronze Spray, Silk Bronze/Gold PLA, Matte Charcoal, or Marble PLA"),
    ]
    tbl_s = doc.add_table(rows=1, cols=2)
    tbl_s.style = "Table Grid"
    tbl_s.rows[0].cells[0].text = "Setting"
    tbl_s.rows[0].cells[1].text = "Recommendation"
    for c in tbl_s.rows[0].cells:
        c.paragraphs[0].runs[0].bold = True
    for sk, sv in spec_rows:
        r_cells = tbl_s.add_row().cells
        r_cells[0].text = sk
        r_cells[0].paragraphs[0].runs[0].bold = True
        r_cells[1].text = sv

    doc.add_heading(f"Collect the Full @CosplayDad3D {series_name} Series!", level=3)
    p_ser = doc.add_paragraph(
        f"This sculpt is an individual release in our {series_name} series — dead-flat, wobble-free 1-piece "
        "creatures and critters engineered to perch right on your bookshelf ledge or hardcover stacks! "
        "Check my @CosplayDad3D profile & Collection for the rest of the lineup:"
    )
    p_ser.runs[0].font.size = Pt(11)
    series_wings = [
        (
            "Fantasy & Dark-Academia Wing: ",
            "Carved Tome Dragon Nest Book Nook, Supine 4-Paw Book-Holder Baby Dragon, Curled-Tentacle Shelf Octopus, "
            "Sleeping Book Dragon, Prowling Shelf Dragon, Brooding Baby Gargoyle & Nine-Tailed Kitsune.",
        ),
        (
            "Cozy Library Critters Wing: ",
            "Sleeping Shelf Highland Cow, Sleepy Baby Otter, Chubby Baby Pygmy Hippo, Floppy-Eared Basset Pup, "
            "Lop Shelf Bunny, Perched Little Owl & Apron-Wearing Library Mouse!",
        ),
    ]
    for wk, wv in series_wings:
        pw_p = doc.add_paragraph(style="List Bullet")
        pw_p.add_run(wk).bold = True
        pw_p.add_run(wv)

    p_cta = doc.add_paragraph()
    p_cta.add_run(
        "\nPost a Make showing yours on your bookshelf — and tell me in the comments which animal or creature "
        "you want added to the shelf next! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button in Description Toolbar)", level=3)
    assert len(cfg["boost_title"]) <= 60
    p_bt = doc.add_paragraph(style="List Bullet")
    p_bt.add_run("Boost Title (<=60 chars): ").bold = True
    p_bt.add_run(cfg["boost_title"])
    p_bm = doc.add_paragraph(style="List Bullet")
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(cfg["boost_msg"])

    doc.add_heading("Section 5 — Step 3: Add Print Profile (.3MF)", level=2)
    assert len(cfg["profile_name"]) <= 50
    step3 = [
        ("Upload .3MF File:", f" {cfg['bmf_name']}  (right inside this folder!)"),
        ("Print Profile Name (<=50 chars):", f" {cfg['profile_name']}"),
        ("Print Profile Cover Photo:", " 05_RealLife_3_Bambu_PEI_BuildPlate.jpg"),
        ("Print Profile Description:", f" {cfg['profile_desc']}"),
    ]
    for k, v in step3:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    try:
        doc.save(out_path)
    except PermissionError:
        alt_doc = out_path.with_name(out_path.stem + "_UPDATED" + out_path.suffix)
        doc.save(alt_doc)
        print(f"  [NOTE] {out_path.name} is open in Word -> saved {alt_doc.name}")


def write_instagram_docx(out_path: Path, cfg: dict[str, Any], series_name: str) -> None:
    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    h1 = doc.add_heading(f"{cfg['code']} — Instagram 4:5 Carousel & Ad Guide ({series_name})", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All 6 native 4:5 vertical files (5 crisp 1440x1800 JPGs + 1 smooth 360-degree spin MP4) "
        "are right inside this Instagram_Ready/ folder in exact swipe order:"
    ).bold = True

    slides = [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1 Option A — Dark studio bronze print scroll-stopper cover; OR use 01b_IG_Hero_Bookshelf_4x5_1440x1800.jpg!)",
        "02_IG_Bookshelf_Lifestyle_Showcase_4x5_1440x1800.jpg  (Slide 2 — Cozy walnut bookshelf styling w/ real FDM layer texture)",
        "03_IG_360_Turntable_Spin_4x5_1080x1350.mp4  (Slide 3 — Smooth showcase video)",
        "04_IG_Studio_Detail_Angle_4x5_1440x1800.jpg  (Slide 4 — Close-up antique bronze patina & sculpt detail)",
        "05_IG_Bambu_PEI_BuildPlate_4x5_1440x1800.jpg  (Slide 5 — Real raw PLA print fresh on Bambu PEI plate w/ tree supports)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA)",
    ]
    for s in slides:
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(cfg["ig_caption"].format(series_name=series_name))
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Story Sticker, Comment-to-DM & $5/Day Desktop Meta Ads Targeting", level=2)
    tips = [
        (
            "ManyChat / Comment Keyword:",
            f" Ask followers to comment '{cfg['dm_keyword']}' (or tap Link in Bio @cosplaydad3d) — remind mobile users "
            "to tap 'Collect / Save' on MakerWorld so it's waiting in Bambu Studio on their PC!",
        ),
        (
            "Story Link Sticker:",
            f" Share Slide 2 (Bookshelf Lifestyle) or Slide 3 (360 Spin) to Stories with link sticker '{cfg['story_label']}'.",
        ),
        (
            "Desktop Meta Ads Manager Audience ($5/day — never iOS Boost button!):",
            " Narrowed AND targeting: Interest Layer 1 = (3D Printing OR Bambu Lab)  AND  "
            "Interest Layer 2 = (Books, Fantasy Fiction, Reading, Dark Academia, or Home Decor). Ages 21-60, US/CA/UK/EU/AU.",
        ),
    ]
    for k, v in tips:
        pb = doc.add_paragraph(style="List Bullet")
        pb.add_run(k).bold = True
        pb.add_run(v)

    try:
        doc.save(out_path)
    except PermissionError:
        alt_doc = out_path.with_name(out_path.stem + "_UPDATED" + out_path.suffix)
        doc.save(alt_doc)
        print(f"  [NOTE] {out_path.name} is open in Word -> saved {alt_doc.name}")


MODELS_CONFIG: dict[str, dict[str, Any]] = {
    "MW_74": {
        "code": "MW_74",
        "folder": "MW_74_Baby_Dragon_Nest_In_Book",
        "stl_name": "Baby_Dragon_Nest_In_Book_Clean_mm.stl",
        "bmf_name": "Baby_Dragon_Nest_In_Book_Clean_mm.3mf",
        "stl_note": "190.5mm hardcover-scale watertight 1-piece carved book nook w/ planar-trued standing base & overhanging dragon tail.",
        "mw_titles": [
            "Baby Dragon Nest in Book - Carved Tome Book Nook",
            "Sleeping Dragon in Ancient Grimoire - Book Nook",
            "Carved Tome Baby Dragon Shelf Sitter & Bookend",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "book nook, booknook, book dragon, baby dragon, dragon, bookshelf, bookshelf decor, shelf sitter, bookend, grimoire, tome, romantasy, fantasy decor, dark academia, library",
        "cover_title_4x3": "DRAGON NEST BOOK NOOK",
        "cover_sub_4x3": "190.5MM CARVED GRIMOIRE  •  OVERHANGING SPADE TAIL",
        "cover_title_3x4": "DRAGON BOOK NOOK",
        "cover_sub_3x4": "1-PIECE CARVED TOME  •  0.00MM WOBBLE",
        "cover_pills": ["MATCHES HARDCOVER HEIGHT", "1-PIECE BAMBU PRINT", "STL + .3MF INCLUDED"],
        "callout_title": "TRUE HARDCOVER HEIGHT  •  DEAD-FLAT BASE",
        "callout_sub": "SLIDES RIGHT BETWEEN REAL NOVELS WITH 15.5MM SHELF-OVERHANGING TAIL",
        "callouts": [
            ("L", 0.35, (0.37, 0.34), "RAISED GRIMOIRE SPINE", "Weathered Ribbed Tome Relief", (232, 179, 86)),
            ("L", 0.55, (0.43, 0.48), "HOLLOWED CAVE POCKET", "Curled Baby Dragon Sculpt", (20, 202, 118)),
            ("L", 0.74, (0.43, 0.805), "96 CM² PLANAR BASE", "Stands Dead-Vertical (0mm Rock)", (232, 179, 86)),
            ("R", 0.36, (0.58, 0.36), "190.5MM TOME HEIGHT", "Matches Standard Hardcovers", (20, 202, 118)),
            ("R", 0.56, (0.56, 0.58), "280K WATERTIGHT MESH", "Crisp Scales & Stone Cracks", (232, 179, 86)),
            ("R", 0.75, (0.52, 0.82), "15.5MM DRAPED TAIL", "Hangs Over Front Shelf Lip!", (20, 202, 118)),
        ],
        "bookshelf_title": "SLIDES RIGHT BETWEEN YOUR FAVORITE NOVELS",
        "bookshelf_sub": "SHOWN IN ANTIQUE BRONZE FINISH ON A DARK-ACADEMIA WALNUT BOOKSHELF",
        "hero_4x3": "01_EmberStage_HERO_0deg_bright_editorial_4x3_2400x1800.jpg",
        "detail_4x3": "03_EmberStage_Shot03_270deg_sculpted_3_4_4x3_2400x1800.jpg",
        "alt_4x3": "02_EmberStage_Shot02_0deg_sculpted_obsidian_4x3_2400x1800.jpg",
        "pei_photo": "09_Bambu_BuildPlate_TreeSupports_Spine34.jpg",
        "cad_sheet": "03_Baby_Dragon_Nest_In_Book_4View_Clay_Sheet.jpg",
        "printers": "Bambu Lab P1S / P2S / X1C / H2S / A1 (256x256mm Textured PEI Plate)",
        "desc_heading": "Slide an Ancient Carved Dragon Tome Right Alongside Your Real Hardcovers!",
        "desc_lead": (
            "Sized at 190.5 mm tall to match real fantasy hardcovers, this 1-piece carved grimoire hides a sleeping "
            "baby dragon curled snugly inside a weathered cavern in the front cover — while its scaly spade-tipped "
            "tail drapes 15.5 mm out over the front lip of your bookshelf!"
        ),
        "desc_bullets": [
            ("True Hardcover Book-Nook Scale (151 x 131 x 190.5 mm): ", "Prints upright in one solid piece on any 256x256 mm Bambu plate (and scales cleanly to 80% for A1 Mini or paperback shelves)."),
            ("Precision-Trued 96 cm² Standing Base: ", "Planar-trued bottom stands dead-vertical with 0.00 mm rock between books while preserving 100% of the overhanging front tail."),
            ("100% Watertight 2-Manifold Mesh: ", "Zero open edges, zero non-manifold geometry, with the @cosplaydad3d Foundry Shield recessed cleanly underneath."),
        ],
        "boost_title": "Guarding Your Fantasy Shelf? Toss This Dragon a Boost!",
        "boost_msg": "If this sleepy tome dragon earned a spot between your favorite books, a Boost helps fuel the next sculpt in our Shelf-Edge Companions series. Share a photo of your painted nook!",
        "profile_name": "0.16mm Crisp Tome & Scales - Tree Supports",
        "profile_desc": "Pre-oriented upright 1-piece carved grimoire on Textured PEI plate. 0.16mm layers, 3 walls, 10% Gyroid infill, Organic Tree Supports (buildplate only, 0.20mm top Z) for clean support pop-off.",
        "ig_title": "DRAGON NEST BOOK NOOK",
        "ig_sub": "1-PIECE CARVED TOME  •  ANTIQUE BRONZE FINISH",
        "cta_headline": "GUARD YOUR BOOKSHELF!",
        "dm_keyword": "NOOK",
        "story_label": "FREE DRAGON BOOK NOOK STL 🐉📚",
        "ig_caption": (
            "Raw off the Bambu build plate -> flat black primer -> warm antique bronze mist... "
            "and suddenly it looks like a 200-year-old cast-bronze grimoire hiding a sleeping baby dragon. 🐉📚✨\n\n"
            "Sized at 190.5mm tall to match real fantasy hardcovers, with a planar-trued standing base and a spade tail "
            "that drapes right over the front edge of your bookshelf!\n\n"
            "🖨️ Part of our {series_name} series (dragons, octopuses, Highland cows, sleepy otters & more — each a separate easy 1-piece print!).\n"
            "🔗 Free STL + Bambu Studio .3MF Profile on MakerWorld — tap the link in bio @cosplaydad3d or search 'CosplayDad3D Dragon Nest in Book'!\n\n"
            "Which shelf companion should I paint bronze next? 👇\n\n"
            "#3dprinting #bambulab #makerworld #booknook #booktok #romantasy #bookshelfdecor #darkacademia #bookdragon #3dprinted #fantasybooks #cosplaydad3d"
        ),
    },
    "MW_78": {
        "code": "MW_78",
        "folder": "MW_78_Laying_On_Back_Book_Baby_Dragon",
        "stl_name": "Laying_On_Back_Book_Baby_Dragon_Clean_mm.stl",
        "bmf_name": "Laying_On_Back_Book_Baby_Dragon_Clean_mm.3mf",
        "stl_note": "Anti-rock supine baby dragon shelf sitter & coplanar 4-paw mini-book/paperback cradle (280k watertight mesh).",
        "mw_titles": [
            "Supine Baby Book Dragon - 4-Paw Book Holder Stand",
            "Happy Baby Dragon on Back - Bookshelf Book Cradle",
            "Baby Dragon Holding Book - Anti-Rock Shelf Sitter",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "book dragon, baby dragon, book holder, book stand, shelf sitter, bookshelf, bookshelf decor, booktok, romantasy, fantasy decor, dark academia, dragon figurine, cute dragon, reading, library",
        "cover_title_4x3": "4-PAW BOOK CRADLE DRAGON",
        "cover_sub_4x3": "ANTI-ROCK WING OUTRIGGERS  •  HOLDS REAL BOOKS!",
        "cover_title_3x4": "BOOK-HOLDER DRAGON",
        "cover_sub_3x4": "COPLANAR 4-PAW BOOK CRADLE  •  0MM ROCK",
        "cover_pills": ["74MM ANTI-ROCK WING STANCE", "LEVEL 4-PAW BOOK CRADLE", "1-PIECE STL + .3MF"],
        "callout_title": "ZERO-ROCK SUPINE BASE  •  4-PAW BOOK CRADLE",
        "callout_sub": "ENGINEERED SO HE NEVER ROLLS ON HIS SPINE WHILE HOLDING YOUR CURRENT READ",
        "callouts": [
            ("L", 0.34, (0.425, 0.51), "HAPPY GRINNING SCULPT", "Crisp Teeth, Scales & Belly Plates", (232, 179, 86)),
            ("L", 0.54, (0.455, 0.61), "UNCUT WING OUTRIGGERS", "74mm Stance Stops Side-to-Side Roll", (20, 202, 118)),
            ("L", 0.74, (0.475, 0.67), "FLAT HIDDEN DORSAL PAD", "0.00mm Wobble on Wood Shelves", (232, 179, 86)),
            ("R", 0.35, (0.605, 0.42), "COPLANAR 4-PAW CRADLE", "Level Pads Balance Real Books!", (20, 202, 118)),
            ("R", 0.55, (0.565, 0.56), "1-PIECE BAMBU PRINT", "Tree Supports Touch Back Only", (232, 179, 86)),
            ("R", 0.74, (0.722, 0.70), "DRAPED SPADE TAIL", "Hangs Over Your Bookshelf Lip", (20, 202, 118)),
        ],
        "callout_pad_4side": (0.20, 0.10, 0.25),
        "cover_3x4_pad_4side": (0.26, 0.22, 0.08),
        "cover_3x4_zoom": 1.0,
        "comp_right_pad_4side": (0.22, 0.18, 0.06),
        "cta_inset_pad_4side": (0.18, 0.18, 0.06),
        "cta_inset_zoom": 1.0,
        "bookshelf_title": "HAPPILY HOLDS YOUR NEXT READ ON ALL 4 PAWS",
        "bookshelf_sub": "SHOWN IN ANTIQUE BRONZE FINISH CRADLING A HARDCOVER TOME ON THE SHELF",
        "hero_4x3": "01_EmberStage_HERO_0deg_bright_editorial_4x3_2400x1800.jpg",
        "detail_4x3": "02_EmberStage_Shot02_0deg_sculpted_obsidian_4x3_2400x1800.jpg",
        "alt_4x3": "04_EmberStage_Shot04_0deg_sculpted_3_4_4x3_2400x1800.jpg",
        "pei_photo": "08_Bambu_BuildPlate_TreeSupports_Front34.jpg",
        "cad_sheet": "04_Laying_On_Back_Book_Baby_Dragon_BookFit_And_MakerMark_Verify.jpg",
        "printers": "Bambu Lab P1S / P2S / X1C / H2S / A1 / A1 Mini (Textured PEI Plate)",
        "desc_heading": "Rolled Onto His Back in Pure Bliss — Ready to Hold Your Current Read on All Four Paws!",
        "desc_lead": (
            "Most supine dragon sculpts rock endlessly on their curved spine ridge the second you touch them. "
            "We engineered this cheerful baby dragon with smoothly flexed 74 mm wing outriggers, a hidden dead-flat "
            "dorsal pad, and coplanar leveled paw pads so he sits rock-solid at the edge of your bookshelf — even "
            "while balancing a real paperback, mini-tome, or small e-reader right across his four raised paws!"
        ),
        "desc_bullets": [
            ("Zero-Cut 74 mm Wing Outriggers + Flat Dorsal Base: ", "100% of his wing ribs, scalloped membranes, and wing claws remain uncut while kissing the shelf plane for 0.00 mm side-to-side rock."),
            ("Coplanar 4-Paw Book Cradle: ", "Subtle ankle & paw-pad leveling gives real paperbacks and compact hardcovers a balanced 4-point perch."),
            ("Unscarred Show Surfaces: ", "Organic tree supports touch only his underside dorsal/wing base on the build plate, leaving his grinning face, belly plates, and paws pristine!"),
        ],
        "boost_title": "Made You Smile on Your Bookshelf? Toss Him a Boost!",
        "boost_msg": "If this happy little book-holding dragon earned a spot holding your TBR read, a Boost helps fund our next Shelf-Edge Companions sculpt. Drop a Make showing what book yours is holding!",
        "profile_name": "0.16mm Anti-Rock Supine - Tree Supports",
        "profile_desc": "Pre-oriented 1-piece supine dragon on Textured PEI plate. 0.16mm layers, 3 walls, 12% Gyroid infill, Organic Tree Supports (buildplate only) keeping belly, grin, and 4 raised paws unscarred.",
        "ig_title": "4-PAW BOOK HOLDER DRAGON",
        "ig_sub": "RAW PLA -> ANTIQUE BRONZE UPGRADE!",
        "cta_headline": "PRINT YOUR BOOK HOLDER!",
        "dm_keyword": "BOOKDRAGON",
        "story_label": "FREE BOOK-HOLDER DRAGON STL 🐉📖",
        "ig_caption": (
            "Yesterday in raw white PLA I wasn't even sure about him... one quick coat of black primer + antique bronze "
            "spray later, and he might be my favorite bookshelf print yet! 🐉📖🔥\n\n"
            "Rolled onto his back in pure bliss with anti-rock 74mm wing outriggers and leveled 4-paw pads so he can "
            "actually hold a real paperback or compact hardcover without tipping!\n\n"
            "🖨️ Part of our {series_name} series (collectible shelf-edge dragons, octopuses, Highland cows, baby otters & more).\n"
            "🔗 Free STL + Bambu Studio .3MF Print Profile on MakerWorld — tap link in bio @cosplaydad3d or search 'CosplayDad3D Supine Baby Book Dragon'!\n\n"
            "Team Raw Marble/Silk PLA or Team Painted Bronze? Let me know below! 👇\n\n"
            "#3dprinting #bambulab #makerworld #bookdragon #booktok #romantasy #bookholder #bookshelfdecor #darkacademia #3dprinted #readingcommunity #cosplaydad3d"
        ),
    },
    "MW_91": {
        "code": "MW_91",
        "folder": "MW_91_Curled_Tentacle_Shelf_Octopus",
        "stl_name": "Curled_Tentacle_Shelf_Octopus_Clean_mm.stl",
        "bmf_name": "Curled_Tentacle_Shelf_Octopus_Clean_mm.3mf",
        "stl_note": "360-degree dermal-textured shelf-edge octopus (fits 180mm A1 Mini & 256mm plates) w/ 20.7mm draped front tentacles.",
        "mw_titles": [
            "Curled-Tentacle Shelf Octopus - Ledge Sitter",
            "Dark Academia Shelf-Edge Octopus Bookshelf Decor",
            "Nautical Kraken Octopus Shelf Sitter - A1 Mini OK",
        ],
        "category": "Household > Home Decor  (or Hobby & DIY > Sculptures / Miniatures)",
        "tags": "octopus, tentacle, kraken, nautical, ocean, marine, dark academia, shelf sitter, bookshelf, bookshelf decor, booktok, desk buddy, cephalopod, library decor, coastal",
        "cover_title_4x3": "SHELF-EDGE KRAKEN OCTOPUS",
        "cover_sub_4x3": "20.7MM DRAPED FRONT TENTACLES  •  360° SKIN RELIEF",
        "cover_title_3x4": "SHELF-EDGE OCTOPUS",
        "cover_sub_3x4": "20.7MM OVERHANGING ARMS  •  A1 MINI OK",
        "cover_pills": ["FITS A1 MINI & ALL BAMBU", "PLANAR 0MM-WOBBLE BASE", "1-PIECE STL + .3MF"],
        "callout_title": "360° DERMAL TEXTURE  •  SHELF-LIP OVERHANG",
        "callout_sub": "SIX SPIRALED ARMS SIT COPLANAR ON THE SHELF WHILE TWIN FRONT TENTACLES DRAPE OVER",
        "callouts": [
            ("L", 0.34, (0.48, 0.36), "360° DERMAL PAPILLAE", "Pebbled Mantle & Leathery Folds", (232, 179, 86)),
            ("L", 0.54, (0.31, 0.57), "CRISP SUCTION-CUP RIMS", "Catches Metallic Dry-Brush & Light", (20, 202, 118)),
            ("L", 0.74, (0.47, 0.78), "20.7MM DRAPED TENTACLES", "Hangs Naturally Over Shelf Edge!", (232, 179, 86)),
            ("R", 0.35, (0.55, 0.44), "EXPRESSIVE CEPHALOPOD EYES", "Deep Brow Ridges for Easy Painting", (20, 202, 118)),
            ("R", 0.55, (0.64, 0.58), "COPLANAR SPIRALED ARMS", "Planar-Trued Base (0.00mm Rock)", (232, 179, 86)),
            ("R", 0.74, (0.58, 0.72), "149 x 151MM FOOTPRINT", "1-Piece Print on A1 Mini & P1S/X1C", (20, 202, 118)),
        ],
        "bookshelf_title": "DRAPES EFFORTLESSLY OVER YOUR BOOKSHELF LIP",
        "bookshelf_sub": "SHOWN IN ANTIQUE BRONZE FINISH GUARDING A DARK-ACADEMIA NAUTICAL LIBRARY",
        "hero_4x3": "01_EmberStage_HERO_0deg_sculpted_obsidian_4x3_2400x1800.jpg",
        "detail_4x3": "03_EmberStage_Shot03_0deg_ring_top_sculpt_4x3_2400x1800.jpg",
        "alt_4x3": "02_EmberStage_Shot02_0deg_moonlight_rim_4x3_2400x1800.jpg",
        "pei_photo": "08_Bambu_BuildPlate_TreeSupports_Front.jpg",
        "cad_sheet": "03_Curled_Tentacle_Shelf_Octopus_4View_Clay_Sheet.jpg",
        "printers": "Bambu Lab A1 Mini (180x180mm) & P1S / P2S / X1C / H2S / A1 (Textured PEI Plate)",
        "desc_heading": "Turn Any Bookshelf, Study Desk, or Monitor Ledge Into a Dark-Academia Captain's Study!",
        "desc_lead": (
            "Sculpted 360 degrees with multi-scale cephalopod dermal papillae, leathery mantle folds, and high-relief "
            "suction cups! Six spiraled tentacles rest dead-flat on your shelf while two curled front tentacles drape "
            "20.7 mm gracefully down over the front wooden lip."
        ),
        "desc_bullets": [
            ("Fits ALL Bambu Printers Including A1 Mini (149.0 x 151.1 x 99.3 mm): ", "Prints in one solid piece with zero assembly required."),
            ("Precision-Trued Bookshelf Pad (0.00 mm Rock): ", "Sits flat and steady on wood shelves, hardcover book stacks, or desk edges while keeping the 20.7 mm front tentacle overhang intact."),
            ("Full 360° Pebbled Mantle Relief: ", "Every dermal bump and suction cup catches metallic bronze wax, Silk PLA sheen, or acrylic dry-brushing with effortless depth."),
        ],
        "boost_title": "Loving This Shelf Kraken? Toss Eight Arms a Boost!",
        "boost_msg": "If this shelf-edge octopus claimed a perch on your bookcase or desk, a Boost helps support our growing Shelf-Edge Companions series. Post a photo of your print color!",
        "profile_name": "0.16mm 360 Dermal Detail - A1 Mini & All Plates",
        "profile_desc": "Pre-oriented 1-piece shelf octopus (fits 180x180mm A1 Mini & 256x256mm plates). 0.16mm layers, 3 walls, 10% Gyroid infill, Organic Tree Supports under the 20.7mm overhanging front tentacles.",
        "ig_title": "SHELF-EDGE OCTOPUS",
        "ig_sub": "20.7MM DRAPED TENTACLES  •  A1 MINI READY",
        "cta_headline": "RELEASE THE SHELF KRAKEN!",
        "dm_keyword": "OCTOPUS",
        "story_label": "FREE SHELF OCTOPUS STL 🐙📚",
        "ig_caption": (
            "Look how the antique bronze paint catches every single suction cup and pebbled mantle fold on this "
            "shelf-edge octopus! 🐙📚✨\n\n"
            "Six spiraled arms sit dead-flat on your shelf while the twin front tentacles drape 20.7mm down over the "
            "front lip — and at 149x151mm, it prints in 1 piece on EVERY Bambu printer (including the A1 Mini!).\n\n"
            "🖨️ Part of our {series_name} collection (dragons, octopuses, sleepy otters, Highland cows & more — all separate easy prints!).\n"
            "🔗 Free STL + Bambu .3MF Profile on MakerWorld — tap link in bio @cosplaydad3d or search 'CosplayDad3D Curled-Tentacle Shelf Octopus'!\n\n"
            "Where would this guy perch — your bookshelf, plant shelf, or PC desk? 👇\n\n"
            "#3dprinting #bambulab #makerworld #octopus #darkacademia #bookshelfdecor #nauticaldecor #kraken #booktok #a1mini #3dprinted #cosplaydad3d"
        ),
    },
}


def build_single_model(
    key: str,
    concept_img_path: Path,
    fdm_img2img_shelf_path: Path,
    series_name: str,
) -> None:
    cfg = MODELS_CONFIG[key]
    series_upper = series_name.upper()
    series_tag = "".join(ch for ch in series_name.lower() if ch.isalnum())

    model_dir = MW_MODELS_DIR / cfg["folder"]
    rp_dir = model_dir / "07_Real_Print_Photos"
    concepts_dir = model_dir / "02_Paint_And_Finish_Concepts"
    stl_src = model_dir / "05_Final_STL_Under500k" / cfg["stl_name"]
    bmf_src = model_dir / "06_Bambu_3MF_Profile" / cfg["bmf_name"]

    mw_ready = model_dir / "MakerWorld_Ready"
    ig_ready = model_dir / "Instagram_Ready"
    ig_src_stage = ig_ready / "_EmberStage_4x5_Sources"

    concepts_dir.mkdir(parents=True, exist_ok=True)
    # Remove any broken cutout-paste file from `02_Paint_And_Finish_Concepts/`
    for bad_cut in concepts_dir.glob("*Cutout*"):
        bad_cut.unlink()

    bs_concept = ImageOps.exif_transpose(Image.open(concept_img_path)).convert("RGB")
    bs_concept.save(concepts_dir / "01_Bookshelf_Lifestyle_Concept_Showcase.jpg", "JPEG", quality=95, optimize=True)

    # Pad top slightly on FDM-layer-preserving bookshelf shot if needed so cover header text never crowds top books/book-edge!
    fdm_raw = ImageOps.exif_transpose(Image.open(fdm_img2img_shelf_path)).convert("RGB")
    bs_fdm_clean = fit_crop(fdm_raw, 2400, 1800, focus_xy=(0.50, 0.52), zoom=1.0)
    bs_fdm_clean.save(concepts_dir / "02_FDM_LayerPreserving_Bookshelf_2400x1800.jpg", "JPEG", quality=95, optimize=True)
    old_03_c = concepts_dir / "03_Img2Img_FDM_LayerPreserving_Bookshelf_2400x1800.jpg"
    if old_03_c.exists():
        old_03_c.unlink()

    # Preserve existing curated GIF & MP4 spin assets before clearing `MakerWorld_Ready/` & `Instagram_Ready/`
    tmp_mw_gif = concepts_dir / "_tmp_mw.gif"
    tmp_mw_mp4 = concepts_dir / "_tmp_mw.mp4"
    tmp_ig_spin = concepts_dir / "_tmp_ig_spin.mp4"
    has_mw_gif = False
    has_mw_mp4 = False
    has_ig_mp4 = False
    if (mw_ready / "10_Gallery_5_360_Turntable_Spin.gif").exists():
        shutil.copy2(mw_ready / "10_Gallery_5_360_Turntable_Spin.gif", tmp_mw_gif)
        has_mw_gif = True
    if (mw_ready / "10b_360_Turntable_Spin_4x3.mp4").exists():
        shutil.copy2(mw_ready / "10b_360_Turntable_Spin_4x3.mp4", tmp_mw_mp4)
        has_mw_mp4 = True
    if (ig_ready / "03_IG_360_Turntable_Spin_4x5_1080x1350.mp4").exists():
        shutil.copy2(ig_ready / "03_IG_360_Turntable_Spin_4x5_1080x1350.mp4", tmp_ig_spin)
        has_ig_mp4 = True

    mw_ready.mkdir(parents=True, exist_ok=True)
    ig_ready.mkdir(parents=True, exist_ok=True)

    for folder_to_clean in (mw_ready, ig_ready):
        for existing in list(folder_to_clean.iterdir()):
            if existing.is_file() and not existing.name.startswith("~$"):
                try:
                    existing.unlink()
                except PermissionError:
                    print(f"  [LOCKED] Keeping open file {existing.name}")

    hero_src = rp_dir / cfg["hero_4x3"]
    detail_src = rp_dir / cfg["detail_4x3"]
    alt_src = rp_dir / cfg["alt_4x3"]
    pei_src = rp_dir / cfg["pei_photo"]
    cad_src = rp_dir / cfg["cad_sheet"]
    mw_spin_mp4 = rp_dir / "06_EmberStage_360_Spin_4x3.mp4"

    # 1. Copy STL & 3MF into `MakerWorld_Ready/`
    if stl_src.exists():
        shutil.copy2(stl_src, mw_ready / stl_src.name)
    if bmf_src.exists():
        shutil.copy2(bmf_src, mw_ready / bmf_src.name)

    # 2. Covers 01 (4:3) & 02 (3:4) on REAL Bronze Print!
    hero_padded = pad_top_dark_velvet(Image.open(hero_src).convert("RGB"), pad_frac=0.11)
    cov_4x3_base = fit_crop(hero_padded, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.02)
    cov_4x3 = draw_header_and_pills(
        cov_4x3_base,
        badge_text=f"{series_upper}  •  1-PIECE BAMBU PRINT",
        title_text=cfg["cover_title_4x3"],
        sub_text=cfg["cover_sub_4x3"],
        bottom_pills=cfg["cover_pills"],
    )
    cov_4x3.save(mw_ready / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    cov_3x4_pad = cfg.get("cover_3x4_pad_4side")
    cov_3x4_src = pad_dark_velvet_4side(Image.open(hero_src).convert("RGB"), *cov_3x4_pad) if cov_3x4_pad else hero_padded
    cov_3x4_base = fit_crop(cov_3x4_src, 1800, 2400, focus_xy=(0.50, 0.52), zoom=cfg.get("cover_3x4_zoom", 1.22))
    cov_3x4 = draw_header_and_pills(
        cov_3x4_base,
        badge_text=series_upper,
        title_text=cfg["cover_title_3x4"],
        sub_text=cfg["cover_sub_3x4"],
        bottom_pills=cfg["cover_pills"][:2],
    )
    cov_3x4.save(mw_ready / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=95, optimize=True)

    # 2b. Alternate FDM-Layer-Preserving Bookshelf Main Covers (`01b` 4:3 & `02b` 3:4)
    # Extend top dark-wood/library headroom slightly so header text sits cleanly ABOVE the book/dragon/octopus!
    bs_cov_padded = pad_dark_velvet_4side(bs_fdm_clean, top_frac=0.15, bot_frac=0.06, side_frac=0.0, bg_rgb=(16, 13, 11))
    cov_4x3_bs = draw_header_and_pills(
        fit_crop(bs_cov_padded, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0),
        badge_text=f"{series_upper}  •  1-PIECE BAMBU PRINT",
        title_text=cfg["cover_title_4x3"],
        sub_text=cfg["cover_sub_4x3"],
        bottom_pills=cfg["cover_pills"],
        top_scrim_frac=0.29,
    )
    cov_4x3_bs.save(mw_ready / "01b_Cover_Web_Bookshelf_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    bs_3x4_pad = (0.24, 0.18, 0.06) if key == "MW_78" else (0.18, 0.12, 0.0)
    bs_3x4_src = pad_dark_velvet_4side(bs_fdm_clean, *bs_3x4_pad, bg_rgb=(16, 13, 11))
    cov_3x4_bs = draw_header_and_pills(
        fit_crop(bs_3x4_src, 1800, 2400, focus_xy=(0.50, 0.50), zoom=1.0),
        badge_text=series_upper,
        title_text=cfg["cover_title_3x4"],
        sub_text=cfg["cover_sub_3x4"],
        bottom_pills=cfg["cover_pills"][:2],
        top_scrim_frac=0.28,
    )
    cov_3x4_bs.save(mw_ready / "02b_Cover_App_Bookshelf_3x4_1800x2400.jpg", "JPEG", quality=95, optimize=True)

    # 3. Real-Life Photos 03-05 (ZERO TEXT / ZERO LINES!)
    Image.open(hero_src).convert("RGB").save(
        mw_ready / "03_RealLife_1_Bronze_Studio_Hero_4x3.jpg", "JPEG", quality=95, optimize=True
    )
    Image.open(detail_src).convert("RGB").save(
        mw_ready / "04_RealLife_2_Bronze_Detail_Angle_4x3.jpg", "JPEG", quality=95, optimize=True
    )
    pei_im = ImageOps.exif_transpose(Image.open(pei_src)).convert("RGB")
    pei_im = ImageEnhance.Contrast(pei_im).enhance(1.05).filter(ImageFilter.UnsharpMask(radius=1.2, percent=36, threshold=3))
    pei_im.save(mw_ready / "05_RealLife_3_Bambu_PEI_BuildPlate.jpg", "JPEG", quality=95, optimize=True)

    # 4. Gallery 06-10 (Callouts, Raw-to-Bronze Comparison, Bookshelf Display Showcase, CAD 4-View, 360 Spin GIF)
    # 4. Gallery 06-10 (using the photorealistic FDM-Layer-Preserving Bookshelf shot — ZERO cutout stickers!)
    s06_shelf = draw_header_and_pills(
        fit_crop(bs_cov_padded, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0),
        badge_text=f"{series_upper}  •  BOOKSHELF DISPLAY",
        title_text=cfg["bookshelf_title"],
        sub_text=cfg["bookshelf_sub"],
        bottom_pills=["PLANAR-TRUED 0.00MM WOBBLE BASE", "COLLECT THE FULL SERIES @COSPLAYDAD3D"],
        top_scrim_frac=0.28,
    )
    s06_shelf.save(mw_ready / "06_Gallery_1_Bookshelf_Display_Idea_4x3.jpg", "JPEG", quality=95, optimize=True)
    bs_fdm_clean.save(mw_ready / "06b_Gallery_1b_Bookshelf_Clean_4x3.jpg", "JPEG", quality=95, optimize=True)

    s07_call = build_callout_slide(
        hero_src,
        series_upper=series_upper,
        title_text=cfg["callout_title"],
        sub_text=cfg["callout_sub"],
        callouts=cfg["callouts"],
        bottom_pills=cfg["cover_pills"],
        pad_4side=cfg.get("callout_pad_4side", (0.12, 0.0, 0.0)),
    )
    s07_call.save(mw_ready / "07_Gallery_2_Feature_Callouts_4x3.jpg", "JPEG", quality=95, optimize=True)

    s08_comp = build_finish_comparison_slide(
        pei_src,
        hero_src,
        series_upper=series_upper,
        right_pad_4side=cfg.get("comp_right_pad_4side", (0.06, 0.06, 0.0)),
    )
    s08_comp.save(mw_ready / "08_Gallery_3_Raw_PLA_To_Bronze_Showcase_4x3.jpg", "JPEG", quality=95, optimize=True)

    if cad_src.exists():
        cad_im = Image.open(cad_src).convert("RGB")
        fit_crop(cad_im, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0).save(
            mw_ready / "09_Gallery_4_CAD_4View_And_Fit_Verify_4x3.jpg", "JPEG", quality=95, optimize=True
        )

    if has_mw_gif and tmp_mw_gif.exists():
        shutil.copy2(tmp_mw_gif, mw_ready / "10_Gallery_5_360_Turntable_Spin.gif")
        tmp_mw_gif.unlink()
    elif mw_spin_mp4.exists():
        encode_spin_gif(mw_spin_mp4, mw_ready / "10_Gallery_5_360_Turntable_Spin.gif")

    if has_mw_mp4 and tmp_mw_mp4.exists():
        shutil.copy2(tmp_mw_mp4, mw_ready / "10b_360_Turntable_Spin_4x3.mp4")
        tmp_mw_mp4.unlink()
    elif mw_spin_mp4.exists():
        shutil.copy2(mw_spin_mp4, mw_ready / "10b_360_Turntable_Spin_4x3.mp4")

    write_makerworld_docx(mw_ready / "00_MAKERWORLD_UPLOAD_ANSWERS.docx", cfg, series_name=series_name, series_tag=series_tag)

    # 5. Build flat `Instagram_Ready/` (`1440x1800` native `4:5` vertical slides!)
    ig1_src_candidate = ig_src_stage / cfg["hero_4x3"].replace("_4x3_2400x1800.jpg", "_4x5_1440x1800.jpg")
    ig1_raw = Image.open(ig1_src_candidate if ig1_src_candidate.exists() else hero_src).convert("RGB")
    ig1_padded = pad_top_dark_velvet(ig1_raw, pad_frac=0.11)
    ig1_base = fit_crop(ig1_padded, 1440, 1800, focus_xy=(0.50, 0.52), zoom=1.08)
    ig1 = draw_header_and_pills(
        ig1_base,
        badge_text=f"{series_upper}  •  FREE 3D PRINT",
        title_text=cfg["ig_title"],
        sub_text=cfg["ig_sub"],
        bottom_pills=["SWIPE FOR BOOKSHELF LOOK ->", "FREE STL ON MAKERWORLD"],
    )
    ig1.save(ig_ready / "01_IG_Hero_Cover_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    # Slide 1b (Alternate Bookshelf Hero Cover 4:5!) & Slide 2 (Clean Bookshelf 4:5!)
    ig_bs_pad = (0.18, 0.14, 0.04) if key == "MW_78" else (0.14, 0.08, 0.0)
    ig_bs_cov_base = fit_crop(pad_dark_velvet_4side(bs_fdm_clean, *ig_bs_pad, bg_rgb=(16, 13, 11)), 1440, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
    ig1b = draw_header_and_pills(
        ig_bs_cov_base,
        badge_text=f"{series_upper}  •  FREE 3D PRINT",
        title_text=cfg["ig_title"],
        sub_text=cfg["ig_sub"],
        bottom_pills=["SWIPE FOR VIDEO ->", "FREE STL ON MAKERWORLD"],
        top_scrim_frac=0.28,
    )
    ig1b.save(ig_ready / "01b_IG_Hero_Bookshelf_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    ig2_clean_src = pad_dark_velvet_4side(bs_fdm_clean, 0.08, 0.08, 0.04, bg_rgb=(16, 13, 11)) if key == "MW_78" else bs_fdm_clean
    fit_crop(ig2_clean_src, 1440, 1800, focus_xy=(0.50, 0.52), zoom=1.0).save(
        ig_ready / "02_IG_Bookshelf_Lifestyle_Showcase_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    # Slide 3: Showcase Video 4:5 MP4
    if has_ig_mp4 and tmp_ig_spin.exists():
        shutil.copy2(tmp_ig_spin, ig_ready / "03_IG_360_Turntable_Spin_4x5_1080x1350.mp4")
        tmp_ig_spin.unlink()

    # Slide 4: Studio Detail Angle 4:5
    ig4_cand = ig_src_stage / cfg["detail_4x3"].replace("_4x3_2400x1800.jpg", "_4x5_1440x1800.jpg")
    ig4_src = ig4_cand if ig4_cand.exists() else alt_src
    fit_crop(Image.open(ig4_src).convert("RGB"), 1440, 1800, focus_xy=(0.50, 0.52), zoom=1.05).save(
        ig_ready / "04_IG_Studio_Detail_Angle_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    # Slide 5: Raw PLA on Bambu PEI Build Plate w/ Tree Supports (`1440x1800`)
    fit_crop(pei_im, 1440, 1800, focus_xy=(0.50, 0.54), zoom=1.02).save(
        ig_ready / "05_IG_Bambu_PEI_BuildPlate_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    # Slide 6: Branded MakerWorld Free Download CTA End-Card (`1440x1800`)
    ig6 = build_ig_cta_slide(
        ig1_src_candidate if ig1_src_candidate.exists() else hero_src,
        series_upper=series_upper,
        cta_headline=cfg["cta_headline"],
        model_sub=cfg["cover_title_4x3"],
        inset_pad_4side=cfg.get("cta_inset_pad_4side", (0.0, 0.0, 0.0)),
        inset_zoom=cfg.get("cta_inset_zoom", 1.15),
    )
    ig6.save(ig_ready / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    write_instagram_docx(ig_ready / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx", cfg, series_name=series_name)

    if ig_src_stage.exists():
        shutil.rmtree(ig_src_stage)

    print(f"[{key}] Built MakerWorld_Ready/ and Instagram_Ready/ ({series_name}) successfully!")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--series-name", default="Shelf-Edge Companions")
    ap.add_argument("--mw74-concept", required=True)
    ap.add_argument("--mw74-fdm", required=True)
    ap.add_argument("--mw78-concept", required=True)
    ap.add_argument("--mw78-fdm", required=True)
    ap.add_argument("--mw91-concept", required=True)
    ap.add_argument("--mw91-fdm", required=True)
    args = ap.parse_args()

    build_single_model("MW_74", Path(args.mw74_concept), Path(args.mw74_fdm), series_name=args.series_name)
    build_single_model("MW_78", Path(args.mw78_concept), Path(args.mw78_fdm), series_name=args.series_name)
    build_single_model("MW_91", Path(args.mw91_concept), Path(args.mw91_fdm), series_name=args.series_name)


if __name__ == "__main__":
    main()
