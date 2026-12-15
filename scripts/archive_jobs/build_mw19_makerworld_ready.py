#!/usr/bin/env python3
"""
Builds the complete, self-contained `MakerWorld_Ready/` + `Instagram_Ready/`
upload packages for `MW_19_Cat_Butt_Christmas_Ornament_Bauble`.

Goal ("Open Folder -> Open Word Doc -> Copy & Paste"):
- `MakerWorld_Ready/`:
    00_MAKERWORLD_UPLOAD_ANSWERS.docx
    Cat_Butt_Christmas_Ornament_Bauble_v1.stl
    Cat_Butt_Christmas_Ornament_Bauble_Profile.3mf
    01_Cover_Web_4x3_2400x1800.jpg
    02_Cover_App_3x4_1800x2400.jpg
    03_RealLife_1_Studio_TealGold_4x3.jpg          (NO TEXT/LINES)
    04_RealLife_2_Festive_Pearl_Garland_4x3.jpg    (NO TEXT/LINES)
    05_RealLife_3_Bambu_PEI_BuildPlate_4x3.jpg     (NO TEXT/LINES + Step 3 Profile Cover)
    06_Gallery_1_Feature_Callouts_4x3.jpg          (Radial non-crossing callouts)
    07_Gallery_2_Unpainted_Vs_Gold_Showcase_4x3.jpg (Dual-panel finish comparison)
    08_Gallery_3_360_Turntable_Spin.gif            (+ 08b_360_Turntable_Spin_4x3.mp4)

- `Instagram_Ready/` (Matched 6-slide 4:5 carousel + spin video + Word guide):
    00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx
    01_IG_Hero_Cover_4x5_1440x1800.jpg
    02_IG_360_Turntable_Spin_4x5_1080x1350.mp4
    03_IG_Studio_Crystal_Ice_4x5_1440x1800.jpg
    04_IG_Festive_Gold_Garland_4x5_1440x1800.jpg
    05_IG_Bambu_PEI_BuildPlate_4x5_1440x1800.jpg
    06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import docx
from docx.shared import Inches, Pt, RGBColor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR.parent))
from path_config import find_drive_root  # noqa: E402

DRIVE_ROOT = find_drive_root()
MW19_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_19_Cat_Butt_Christmas_Ornament_Bauble"
RP_DIR = MW19_DIR / "07_Real_Print_Photos"
STL_SRC = MW19_DIR / "05_Final_STL_Under500k" / "Cat_Butt_Christmas_Ornament_Bauble_v1.stl"
BMF_SRC = MW19_DIR / "06_Bambu_3MF_Profile" / "Cat_Butt_Christmas_Ornament_Bauble_Profile.3mf"

MW_READY = MW19_DIR / "MakerWorld_Ready"
IG_READY = MW19_DIR / "Instagram_Ready"
IG_SRC_STAGE = IG_READY / "_EmberStage_4x5_Sources"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"


def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def fit_crop(im: Image.Image, tw: int, th: int, focus_xy: tuple[float, float] = (0.5, 0.52), zoom: float = 1.0) -> Image.Image:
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
    return im.crop((x0, y0, int(round(x0 + cw)), int(round(y0 + ch)))).resize((tw, th), Image.Resampling.LANCZOS)


def pad_top_dark_velvet(im: Image.Image, pad_frac: float = 0.11, top_rgb: tuple[int, int, int] = (7, 9, 13)) -> Image.Image:
    """Extend dark studio headroom cleanly above EmberStage shots so cover headlines never touch the eyelet."""
    w, h = im.size
    ph = int(round(h * pad_frac))
    out = Image.new("RGB", (w, h + ph), top_rgb)
    out.paste(im, (0, ph))
    # Smoothly feather the join seam across top 6% of original image
    arr = np.asarray(out, dtype=np.float32).copy()
    band = max(12, int(h * 0.06))
    for dy in range(band):
        t = dy / float(band)
        t = t * t * (3.0 - 2.0 * t)
        y = ph + dy
        arr[y] = np.array(top_rgb, dtype=np.float32) * (1.0 - t) + arr[y] * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_top_scrim(im: Image.Image, frac: float = 0.30, opacity: float = 0.88) -> Image.Image:
    arr = np.asarray(im, dtype=np.float32).copy()
    h = arr.shape[0]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    t = np.clip((frac - yy) / (frac * 0.58), 0.0, 1.0)
    t = (t * t * (3.0 - 2.0 * t)) * opacity
    dark = np.array([[[10.0, 13.0, 18.0]]], dtype=np.float32)
    arr = arr * (1.0 - t[..., None]) + dark * t[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def apply_bottom_scrim(im: Image.Image, start_frac: float = 0.82, opacity: float = 0.82) -> Image.Image:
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
) -> Image.Image:
    canvas = apply_top_scrim(im, frac=0.31, opacity=0.90)
    if bottom_pills:
        canvas = apply_bottom_scrim(canvas, start_frac=0.84, opacity=0.80)
    canvas = canvas.convert("RGBA")
    w, h = canvas.size
    portrait = h > w

    badge_sz = 42 if not portrait else 38
    title_sz = 142 if not portrait else 118
    sub_sz = 62 if not portrait else 50

    f_badge = load_din(badge_sz, 700, 85)
    f_title = load_din(title_sz, 700, 84)
    f_sub = load_din(sub_sz, 700, 84)

    while (f_title.getbbox(title_text)[2] - f_title.getbbox(title_text)[0]) > w * 0.89 and title_sz > 64:
        title_sz -= 3
        f_title = load_din(title_sz, 700, 84)
    while (f_sub.getbbox(sub_text)[2] - f_sub.getbbox(sub_text)[0]) > w * 0.89 and sub_sz > 34:
        sub_sz -= 2
        f_sub = load_din(sub_sz, 700, 84)

    y_top = int(h * (0.045 if not portrait else 0.055))
    bb = f_badge.getbbox(badge_text)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    px_pad, py_pad = int(badge_sz * 0.70), int(badge_sz * 0.32)
    pw, ph = bw + 2 * px_pad, bh + 2 * py_pad
    px0 = (w - pw) // 2

    tb = f_title.getbbox(title_text)
    tw = tb[2] - tb[0]
    tx = (w - tw) // 2 - tb[0]
    ty = y_top + ph + int(h * 0.018) - tb[1]

    sb = f_sub.getbbox(sub_text)
    sw = sb[2] - sb[0]
    sx = (w - sw) // 2 - sb[0]
    sy = ty + tb[3] + int(h * 0.015) - sb[1]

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
        p_sz = 33 if not portrait else 28
        f_p = load_din(p_sz, 700, 86)
        gap = 18
        bpad_x, bpad_y = 24, 12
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


def build_callout_slide(hero_ice_path: Path) -> Image.Image:
    """
    2400x1800 Feature Anatomy Callout Slide using the crisp silver-white `grazing_ice`
    EmberStage capture. All 6 dogleg callout lines route radially outward to left/right
    dark margins with ZERO crossing lines!
    """
    raw = Image.open(hero_ice_path).convert("RGB")
    padded = pad_top_dark_velvet(raw, pad_frac=0.09)
    base = fit_crop(padded, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
    base = draw_header_and_pills(
        base,
        badge_text="STEALTH HOLIDAY CAMOUFLAGE  •  ANATOMY",
        title_text="CLASSY FROM 5 FT • HILARIOUS UP CLOSE",
        sub_text="TIERED 360° CAT BUTT RELIEF DISGUISED AS VICTORIAN FILIGREE",
        bottom_pills=["280K TRIS CRISP STL", "1-PIECE PRINT", "SILK GOLD OR MATTE PLA"],
    )

    canvas = base.convert("RGBA")
    w, h = canvas.size
    line_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    pill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    pd = ImageDraw.Draw(pill_layer)

    f_head = load_din(34, 700, 85)
    f_sub = load_din(25, 600, 86)

    # (side, pill_y_frac, target_xy_frac, title, subtitle, accent_rgb)
    callouts = [
        ("L", 0.32, (0.485, 0.282), "STURDY HANGING EYELET", "Fits Tree Hooks & Ribbon", (20, 202, 118)),
        ("L", 0.52, (0.352, 0.495), "RAISED TAILS & EARS", "Crisp High-Relief Sculpting", (232, 179, 86)),
        ("L", 0.72, (0.375, 0.690), "LIGHTWEIGHT GYROID CORE", "Won't Droop Tree Branches", (20, 202, 118)),
        ("R", 0.36, (0.545, 0.355), "SCALLOPED CROWN CAP", "Integrated 1-Piece Topper", (232, 179, 86)),
        ("R", 0.55, (0.625, 0.555), "360° CAT BUTT RELIEF", "Sneaky Prank All Around!", (20, 202, 118)),
        ("R", 0.73, (0.600, 0.715), "FILIGREE LATTICE SHELL", "Looks Fancy From 5 Feet!", (232, 179, 86)),
    ]

    pill_w = 520
    pill_h = 112
    for side, py_f, (tx_f, ty_f), c_title, c_sub, acc in callouts:
        py_c = int(py_f * h)
        py0 = py_c - pill_h // 2
        px0 = int(w * 0.048) if side == "L" else int(w - w * 0.048 - pill_w)
        px1 = px0 + pill_w
        py1 = py0 + pill_h

        tx, ty = int(tx_f * w), int(ty_f * h)
        anchor_x = px1 if side == "L" else px0
        elbow_x = anchor_x + (58 if side == "L" else -58)

        # Leader line + target bullseye on `line_layer` FIRST
        ld.line([(anchor_x, py_c), (elbow_x, py_c), (tx, ty)], fill=(*acc, 245), width=5)
        ld.ellipse([tx - 14, ty - 14, tx + 14, ty + 14], fill=(10, 14, 20, 220), outline=(*acc, 255), width=4)
        ld.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=(250, 252, 255, 255))

        # Pill box on `pill_layer` SECOND
        pd.rounded_rectangle(
            [px0, py0, px1, py1],
            radius=22,
            fill=(13, 17, 23, 242),
            outline=(*acc, 235),
            width=3,
        )
        pd.text((px0 + 24, py0 + 18), c_title, font=f_head, fill=(248, 251, 255, 255))
        pd.text((px0 + 24, py0 + 62), c_sub, font=f_sub, fill=(205, 214, 226, 255))

    canvas = Image.alpha_composite(canvas, line_layer)
    canvas = Image.alpha_composite(canvas, pill_layer)
    return canvas.convert("RGB")


def build_finish_comparison_slide(pei_path: Path, garland_path: Path) -> Image.Image:
    """
    2400x1800 Side-by-Side Showcase using two native portrait photos (zero clipping!):
    Left = Raw Grey PLA Print on Bambu PEI Plate, Right = Metallic Gold Holiday Garland Finish!
    """
    pei_raw = ImageOps.exif_transpose(Image.open(pei_path)).convert("RGB")
    gar_raw = ImageOps.exif_transpose(Image.open(garland_path)).convert("RGB")
    # Pad top slightly so the header scrim sits above both baubles without clipping crowns/eyelets
    left_im = ImageEnhance.Contrast(fit_crop(pei_raw, 1188, 1460, focus_xy=(0.50, 0.56), zoom=1.0)).enhance(1.06)
    right_im = ImageEnhance.Contrast(fit_crop(gar_raw, 1188, 1460, focus_xy=(0.50, 0.50), zoom=1.0)).enhance(1.06)

    comp = Image.new("RGB", (2400, 1800), (10, 13, 18))
    comp.paste(left_im, (0, 340))
    comp.paste(right_im, (1212, 340))

    comp = draw_header_and_pills(
        comp,
        badge_text="EASY 1-PIECE PRINT  •  SILK PLA OR PAINTABLE MATTE PLA",
        title_text="OFF THE BUILD PLATE  ->  ON THE TREE",
        sub_text="ORGANIC TREE SUPPORTS POP RIGHT OFF FOR A READY-TO-HANG HEIRLOOM PRANK",
        bottom_pills=["LEFT: RAW PRINT ON BAMBU PEI PLATE", "RIGHT: METALLIC GOLD TREE FINISH"],
    )
    return comp


def build_ig_cta_slide(hero_4x5_path: Path) -> Image.Image:
    """1440x1800 Branded @CosplayDad3D MakerWorld Free Download End-Card."""
    bg = Image.open(hero_4x5_path).convert("RGB").filter(ImageFilter.GaussianBlur(14))
    bg = ImageEnhance.Brightness(bg).enhance(0.38)
    fg = Image.open(hero_4x5_path).convert("RGB")
    fg_crop = fit_crop(fg, 860, 860, focus_xy=(0.50, 0.53), zoom=1.22)

    canvas = bg.convert("RGBA")
    w, h = canvas.size

    # Circular / rounded showcase frame in center
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    bx0, by0 = (w - 860) // 2, 410
    cd.rounded_rectangle([bx0 - 8, by0 - 8, bx0 + 868, by0 + 868], radius=48, fill=(20, 202, 118, 255))

    mask = Image.new("L", (860, 860), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 860, 860], radius=42, fill=255)
    canvas.alpha_composite(card)
    canvas.paste(fg_crop, (bx0, by0), mask)

    f_top = load_din(42, 700, 85)
    f_big = load_din(96, 700, 84)
    f_mid = load_din(52, 700, 85)
    f_cta = load_din(54, 700, 85)
    f_sub = load_din(38, 600, 86)

    d = ImageDraw.Draw(canvas)

    def center_txt(y: int, txt: str, font: ImageFont.FreeTypeFont, fill: tuple[int, int, int, int]) -> None:
        b = font.getbbox(txt)
        tw = b[2] - b[0]
        d.text(((w - tw) // 2 - b[0], y - b[1]), txt, font=font, fill=fill)

    center_txt(95, "FREE 3D PRINTABLE FILE + .3MF PROFILE", f_top, (20, 202, 118, 255))
    center_txt(165, "SNEAK IT ON THE TREE!", f_big, (250, 252, 255, 255))
    center_txt(285, "CAT BUTT FILIGREE BAUBLE ORNAMENT", f_mid, (232, 179, 86, 255))

    # Big MakerWorld CTA Pill at bottom
    pw, ph = 1140, 136
    px0, py0 = (w - pw) // 2, 1365
    d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(20, 202, 118, 255))
    cta_txt = "DOWNLOAD FREE ON MAKERWORLD"
    cb = f_cta.getbbox(cta_txt)
    d.text(((w - (cb[2] - cb[0])) // 2 - cb[0], py0 + 38 - cb[1]), cta_txt, font=f_cta, fill=(7, 24, 15, 255))

    center_txt(1555, "Search \"@CosplayDad3D\" or Tap Link in Bio!", f_mid, (250, 252, 255, 255))
    center_txt(1640, "Bambu Lab P1S / P2S / X1C / A1  •  1-Piece Easy Print", f_sub, (190, 202, 218, 255))
    return canvas.convert("RGB")


def encode_spin_gif(mp4_path: Path, gif_out: Path) -> None:
    """Create a smooth, MakerWorld-friendly (<14 MB) 640x480 12fps looping GIF from the 360° spin MP4."""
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


def write_makerworld_docx(out_path: Path) -> None:
    titles = [
        "Cat Butt Filigree Christmas Bauble - Tree Prank!",
        "Funny Cat Butt Lattice Christmas Tree Ornament",
        "Stealth Cat Butt Holiday Bauble - Gag Gift Print",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars: {t}"

    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    h1 = doc.add_heading("MW_19 — MakerWorld Copy-Paste Upload Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 124, 65)

    p_intro = doc.add_paragraph()
    r = p_intro.add_run(
        "Everything you need is right inside this single MakerWorld_Ready/ folder — "
        "you do NOT need to browse any other folder! Open MakerWorld Upload in your browser and go top-to-bottom:"
    )
    r.bold = True

    doc.add_heading("Section 1 — Top Upload & Raw Model File", level=2)
    b1 = [
        ("Model Type Radio:", " Original"),
        ("Drag Into Raw Model Files:", " Cat_Butt_Christmas_Ornament_Bauble_v1.stl  (right inside this folder!)"),
        ("1-Line File Note:", " Crisp 280k-triangle watertight 1-piece ornament with integrated hanging eyelet."),
        ("Does this model include a Laser & Cut model?:", " No"),
    ]
    for k, v in b1:
        p = doc.add_paragraph(style="List Bullet")
        rk = p.add_run(k)
        rk.bold = True
        p.add_run(v)

    doc.add_heading("Section 2 — Exact File-by-File Image Upload Map (All In This Folder)", level=2)
    map_rows = [
        ("* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg"),
        ("App cover 3:4 (Bambu Handy)", "02_Cover_App_3x4_1800x2400.jpg"),
        ("* Real life photos (Select ALL 3 — zero text!)", "03_RealLife_1_Studio_TealGold_4x3.jpg\n04_RealLife_2_Festive_Pearl_Garland.jpg\n05_RealLife_3_Bambu_PEI_BuildPlate.jpg"),
        ("Model Pictures (Public Carousel — Select these!)", "06_Gallery_1_Feature_Callouts_4x3.jpg\n07_Gallery_2_BuildPlate_To_Gold_Showcase_4x3.jpg\n08_Gallery_3_360_Turntable_Spin.gif\n03_RealLife_1_Studio_TealGold_4x3.jpg\n04_RealLife_2_Festive_Pearl_Garland.jpg"),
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

    doc.add_heading("Section 3 — Model Name, Category, IP-Safe Tags & License", level=2)
    p_t = doc.add_paragraph()
    p_t.add_run("* Model Name (Pick 1 — all verified <= 50 chars):").bold = True
    for idx, t in enumerate(titles, 1):
        rec = "  [RECOMMENDED]" if idx == 1 else ""
        doc.add_paragraph(f"{t}   [{len(t)}/50 chars]{rec}", style="List Bullet")

    meta_items = [
        ("* Category:", " Household > Festive Decor  (or Hobby & DIY > Holiday / Christmas)"),
        ("Tags (Copy-paste comma-separated — 100% IP-safe):", " christmas, christmas ornament, ornament, bauble, cat, cat butt, funny cat, prank, gag gift, white elephant, holiday decor, tree ornament, filigree, cat lover, stocking stuffer"),
        ("* License (Standard Digital File License — all 4 radios):", " No  /  No  /  No  /  No (CRITICAL: set 'Only Bambu Handy?' to NO so PC Bambu Studio users can slice!)"),
        ("* Visibility:", " Public  (Tip: Toggle ON 'Join Exclusive Model Program' if only posting on MakerWorld for +10-25% bonus points!)"),
    ]
    for k, v in meta_items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 4 — Rich-Text Description (Copy Everything Between START & END)", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Looks Like a Classy Victorian Bauble From 5 Feet Away... Until Someone Zooms In!", level=2)
    p_lead = doc.add_paragraph(
        "Sneak this onto the Christmas tree and see how long it takes your family or guests to notice! "
        "From across the room, this looks like a traditional heirloom filigree bauble nestled among the lights and garland. "
        "Up close, the entire 360-degree sphere is sculpted from tiered rows of cats proudly showing off their raised tails and cat butts!"
    )
    p_lead.runs[0].font.size = Pt(11)

    doc.add_heading("Why Cat Parents & Pranksters Love Printing This", level=3)
    bullets_desc = [
        ("Stealth Holiday Camouflage: ", "Blends right into classic gold, silver, or pearl Christmas tree decor until someone leans in for a closer look."),
        ("1-Piece Ready-to-Hang Print: ", "Includes an integrated scalloped ornament crown cap and reinforced top hanging eyelet loop for standard tree hooks or ribbon."),
        ("Crisp 280k-Triangle Mesh: ", "Carefully decimated from our 1.94M-poly sculpt down to a watertight 280k-triangle STL — razor-sharp fur/lattice relief with zero slicer lag."),
        ("Ultimate White Elephant & Stocking Stuffer: ", "Prints fast and light in Silk Gold PLA, Silver PLA, or Matte White PLA (awesome base for metallic gold spray paint!)."),
    ]
    for bk, bv in bullets_desc:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(bk).bold = True
        p.add_run(bv)

    doc.add_heading("Recommended Bambu Studio Print Settings", level=3)
    spec_rows = [
        ("Printer / Plate", "Bambu Lab P1S / P2S / X1C / H2S / A1 / A1 Mini (Textured PEI Plate)"),
        ("Layer Height", "0.12 mm – 0.16 mm (0.16 mm High Quality gives super crisp cat ear & tail relief)"),
        ("Wall Loops", "2 – 3 walls"),
        ("Infill", "10% Gyroid or Lightning (keeps ornament lightweight so tree branches don't droop!)"),
        ("Supports", "Organic Tree Supports — Touching Buildplate Only (0.20 mm Top Z-distance)"),
        ("Filament Ideas", "Silk Gold PLA, Silk Silver/Ice PLA, Ginger Orange PLA, or Matte White + Gold Spray"),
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

    p_cta = doc.add_paragraph()
    p_cta.add_run(
        "\nPost a photo of your tree prank in the Makes & Comments — I'd love to hear how long it took your family to spot it! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button in Description Toolbar)", level=3)
    p_bt = doc.add_paragraph(style="List Bullet")
    p_bt.add_run("Boost Title (<=60 chars): ").bold = True
    p_bt.add_run("Made Someone Double-Take at the Tree? Toss a Boost!")
    p_bm = doc.add_paragraph(style="List Bullet")
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(
        "If this sneaky cat-butt ornament got a laugh at your holiday party or white elephant gift exchange, "
        "a Boost helps fuel our next batch of original @CosplayDad3D sculpts. Drop a photo of yours on the tree!"
    )

    doc.add_heading("Section 5 — Step 3: Add Print Profile (.3MF)", level=2)
    step3 = [
        ("Upload .3MF File:", " Cat_Butt_Christmas_Ornament_Bauble_Profile.3mf  (right inside this folder!)"),
        ("Print Profile Name (<=50 chars):", " 0.16mm Crisp Detail - Organic Tree Supports"),
        ("Print Profile Cover Photo:", " 05_RealLife_3_Bambu_PEI_BuildPlate.jpg"),
        ("Print Profile Description:", " Pre-oriented 1-piece bauble on Textured PEI plate. 0.16mm layers, 3 walls, 10% Gyroid infill, Organic Tree Supports (buildplate only) for easy pop-off removal."),
    ]
    for k, v in step3:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.save(out_path)


def write_instagram_docx(out_path: Path) -> None:
    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    h1 = doc.add_heading("MW_19 — Instagram 4:5 Carousel & Ad Copy Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All 6 native 4:5 vertical files (5 crisp 1440x1800 JPGs + 1 smooth 360° turntable spin MP4) "
        "are right inside this Instagram_Ready/ folder in exact swipe order:"
    ).bold = True

    slides = [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1 — Scroll-stopping zoom-in hook)",
        "02_IG_360_Turntable_Spin_4x5_1080x1350.mp4  (Slide 2 — 18s EmberStage 360° spin video)",
        "03_IG_Studio_Crystal_Ice_4x5_1440x1800.jpg  (Slide 3 — Crisp close-up cat-butt lattice sculpt)",
        "04_IG_Festive_Gold_Garland_4x5_1440x1800.jpg  (Slide 4 — Stealth metallic gold holiday garland look)",
        "05_IG_Bambu_PEI_BuildPlate_4x5_1440x1800.jpg  (Slide 5 — Real print fresh off the Bambu PEI plate)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA)",
    ]
    for s in slides:
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "From 5 feet away, it looks like a classy Victorian heirloom ornament on the tree... "
        "until Grandma puts her glasses on and zooms in. 🐱🎄👀\n\n"
        "Swipe to watch the 360° spin — the entire bauble is sculpted from tiered rows of cats proudly showing off their raised tails and cat butts disguised inside classic holiday filigree!\n\n"
        "🖨️ Free STL + Bambu Studio .3MF Print Profile are live on MakerWorld (link in bio @cosplaydad3d or search 'CosplayDad3D Cat Butt Bauble'!).\n"
        "✨ Prints in 1 piece with an integrated hanging loop — killer in Silk Gold PLA or Matte White + metallic gold spray.\n\n"
        "How long would it take your family to notice this on the tree? Drop your guess below! 👇😂\n\n"
        "#3dprinting #bambulab #makerworld #catlover #christmasornament #funnycats #3dprinted #gagGift #whiteelephant #holidaydecor #catmom #catdad #cosplaydad3d"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Optional Story / ManyChat / Boosted Post Settings", level=2)
    tips = [
        ("Story Link Sticker:", " Share Slide 2 (360° Spin Video) to Stories with a direct MakerWorld link sticker reading 'FREE CAT BUTT ORNAMENT STL 🐱🎄'."),
        ("Meta Ads Audience (If Boosting $5/day):", " Interests: 3D Printing / Bambu Lab  AND  Cats / Funny Gifts (Ages 21–60, US/CA/UK/EU/AU)."),
    ]
    for k, v in tips:
        pb = doc.add_paragraph(style="List Bullet")
        pb.add_run(k).bold = True
        pb.add_run(v)

    doc.save(out_path)


def main() -> None:
    if MW_READY.exists():
        shutil.rmtree(MW_READY)
    MW_READY.mkdir(parents=True, exist_ok=True)
    IG_READY.mkdir(parents=True, exist_ok=True)

    # Source paths from curated `07_Real_Print_Photos/` and `_EmberStage_4x5_Sources/`
    es_hero_dark = RP_DIR / "01_EmberStage_HERO_0deg_dark_hero_plus_4x3_2400x1800.jpg"
    es_ice = RP_DIR / "02_EmberStage_Shot02_0deg_grazing_ice_4x3_2400x1800.jpg"
    es_tealgold = RP_DIR / "03_EmberStage_Shot03_80deg_teal_and_gold_4x3_2400x1800.jpg"
    garland_src = RP_DIR / "00_Cat_Butt_Christmas_Ornament_Gold_Pearl_Garland_Cover.jpg"
    pei_src = RP_DIR / "03_Cat_Butt_Christmas_Ornament_Build_Plate_Supports.jpg"
    mw_spin_mp4 = RP_DIR / "06_EmberStage_360_Spin_4x3.mp4"

    ig_hero_dark = IG_SRC_STAGE / "01_EmberStage_HERO_0deg_dark_hero_plus_4x5_1440x1800.jpg"
    ig_ice = IG_SRC_STAGE / "02_EmberStage_Shot02_0deg_grazing_ice_4x5_1440x1800.jpg"
    ig_tealgold = IG_SRC_STAGE / "03_EmberStage_Shot03_80deg_teal_and_gold_4x5_1440x1800.jpg"
    ig_spin_mp4 = IG_SRC_STAGE / "06_EmberStage_360_Spin_4x5.mp4"

    # -------------------------------------------------------------------------
    # 1. Build `MakerWorld_Ready/`
    # -------------------------------------------------------------------------
    if STL_SRC.exists():
        shutil.copy2(STL_SRC, MW_READY / STL_SRC.name)
    if BMF_SRC.exists():
        shutil.copy2(BMF_SRC, MW_READY / BMF_SRC.name)

    # 01_Cover_Web_4x3 (2400x1800) & 02_Cover_App_3x4 (1800x2400) using Teal & Gold 3/4 Hero
    hero_padded = pad_top_dark_velvet(Image.open(es_tealgold).convert("RGB"), pad_frac=0.10)
    cov_4x3_base = fit_crop(hero_padded, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.02)
    cov_4x3 = draw_header_and_pills(
        cov_4x3_base,
        badge_text="STEALTH HOLIDAY TREE PRANK  •  1-PIECE PRINT",
        title_text="CAT BUTT FILIGREE BAUBLE",
        sub_text="CLASSY FROM 5 FT  •  360° SNEAKY CAT RELIEF UP CLOSE",
        bottom_pills=["INTEGRATED HANGING LOOP", "280K CRISP STL + .3MF", "BAMBU P1S / P2S / A1"],
    )
    cov_4x3.save(MW_READY / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    cov_3x4_base = fit_crop(hero_padded, 1800, 2400, focus_xy=(0.50, 0.51), zoom=1.18)
    cov_3x4 = draw_header_and_pills(
        cov_3x4_base,
        badge_text="STEALTH HOLIDAY TREE PRANK",
        title_text="CAT BUTT BAUBLE",
        sub_text="360° VICTORIAN FILIGREE CAMOUFLAGE",
        bottom_pills=["1-PIECE PRINT", "STL + .3MF INCLUDED"],
    )
    cov_3x4.save(MW_READY / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=95, optimize=True)

    # 03-05 Clean Real-Life Photos (ZERO TEXT / ZERO LINES / ZERO PORTRAIT CLIPPING!)
    rl1 = Image.open(es_hero_dark).convert("RGB")
    rl1.save(MW_READY / "03_RealLife_1_Studio_TealGold_4x3.jpg", "JPEG", quality=95, optimize=True)

    garland_raw = ImageOps.exif_transpose(Image.open(garland_src)).convert("RGB")
    rl2 = ImageEnhance.Contrast(fit_crop(garland_raw, 1800, 2400, focus_xy=(0.50, 0.50), zoom=1.0)).enhance(1.06)
    rl2 = rl2.filter(ImageFilter.UnsharpMask(radius=1.2, percent=36, threshold=3))
    rl2.save(MW_READY / "04_RealLife_2_Festive_Pearl_Garland.jpg", "JPEG", quality=95, optimize=True)

    pei_raw = ImageOps.exif_transpose(Image.open(pei_src)).convert("RGB")
    rl3 = ImageEnhance.Contrast(fit_crop(pei_raw, 1800, 2400, focus_xy=(0.50, 0.50), zoom=1.0)).enhance(1.07)
    rl3 = rl3.filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3))
    rl3.save(MW_READY / "05_RealLife_3_Bambu_PEI_BuildPlate.jpg", "JPEG", quality=95, optimize=True)

    # 06 Callout Diagram + 07 BuildPlate-to-Gold Comparison + 08 360° Spin GIF/MP4
    s06 = build_callout_slide(es_ice)
    s06.save(MW_READY / "06_Gallery_1_Feature_Callouts_4x3.jpg", "JPEG", quality=95, optimize=True)

    s07 = build_finish_comparison_slide(pei_src, garland_src)
    s07.save(MW_READY / "07_Gallery_2_BuildPlate_To_Gold_Showcase_4x3.jpg", "JPEG", quality=95, optimize=True)

    if mw_spin_mp4.exists():
        encode_spin_gif(mw_spin_mp4, MW_READY / "08_Gallery_3_360_Turntable_Spin.gif")
        shutil.copy2(mw_spin_mp4, MW_READY / "08b_360_Turntable_Spin_4x3.mp4")

    write_makerworld_docx(MW_READY / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    # -------------------------------------------------------------------------
    # 2. Build `Instagram_Ready/` (Matched 6-item 4:5 set + .docx, 100% flat!)
    # -------------------------------------------------------------------------
    for existing in list(IG_READY.iterdir()):
        if existing.is_file():
            existing.unlink()

    ig1_src = ig_tealgold if ig_tealgold.exists() else es_tealgold
    ig1_padded = pad_top_dark_velvet(Image.open(ig1_src).convert("RGB"), pad_frac=0.10)
    ig1_base = fit_crop(ig1_padded, 1440, 1800, focus_xy=(0.50, 0.51), zoom=1.06)
    ig1 = draw_header_and_pills(
        ig1_base,
        badge_text="CLASSY FROM 5 FT... ZOOM IN!",
        title_text="CAT BUTT BAUBLE",
        sub_text="360° STEALTH CHRISTMAS TREE PRANK",
        bottom_pills=["SWIPE FOR 360° SPIN ->", "FREE STL ON MAKERWORLD"],
    )
    ig1.save(IG_READY / "01_IG_Hero_Cover_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    if ig_spin_mp4.exists():
        shutil.copy2(ig_spin_mp4, IG_READY / "02_IG_360_Turntable_Spin_4x5_1080x1350.mp4")

    ig3_src = ig_ice if ig_ice.exists() else es_ice
    Image.open(ig3_src).convert("RGB").resize((1440, 1800), Image.Resampling.LANCZOS).save(
        IG_READY / "03_IG_Studio_Crystal_Ice_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    ig4 = ImageEnhance.Contrast(fit_crop(garland_raw, 1440, 1800, focus_xy=(0.50, 0.52), zoom=1.05)).enhance(1.06)
    ig4.save(IG_READY / "04_IG_Festive_Gold_Garland_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    ig5 = ImageEnhance.Contrast(fit_crop(pei_raw, 1440, 1800, focus_xy=(0.50, 0.58), zoom=1.06)).enhance(1.07)
    ig5.save(IG_READY / "05_IG_Bambu_PEI_BuildPlate_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    cta_src = ig_hero_dark if ig_hero_dark.exists() else es_hero_dark
    ig6 = build_ig_cta_slide(cta_src)
    ig6.save(IG_READY / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    write_instagram_docx(IG_READY / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")

    # Remove temporary `_EmberStage_4x5_Sources` staging dir so `Instagram_Ready/` is 100% flat!
    if IG_SRC_STAGE.exists():
        shutil.rmtree(IG_SRC_STAGE)

    print("Built MW_19 MakerWorld_Ready/ and Instagram_Ready/ successfully!")


if __name__ == "__main__":
    main()
