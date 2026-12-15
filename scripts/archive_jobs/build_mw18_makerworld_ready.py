#!/usr/bin/env python3
"""
Builds the complete, self-contained `MakerWorld_Ready/` + `Instagram_Ready/`
upload packages for `MW_18_Christmas_Ornamental_Ball`.

Includes automatic `0.2s -> 8.8s` boomerang trim on the 360° spin MP4/GIF
so the ornament stays 100% centered with zero roll-off!
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import docx
from docx.shared import Pt, RGBColor
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR.parent))
from path_config import find_drive_root  # noqa: E402

DRIVE_ROOT = find_drive_root()
MW18_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_18_Christmas_Ornamental_Ball"
RP_DIR = MW18_DIR / "07_Real_Print_Photos"
STL_SRC = MW18_DIR / "05_Final_STL_Under500k" / "Christmas_Ornamental_Ball_v1.stl"
BMF_SRC = MW18_DIR / "06_Bambu_3MF_Profile" / "Christmas_Ornamental_Ball_Profile.3mf"

MW_READY = MW18_DIR / "MakerWorld_Ready"
IG_READY = MW18_DIR / "Instagram_Ready"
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
    w, h = im.size
    ph = int(round(h * pad_frac))
    out = Image.new("RGB", (w, h + ph), top_rgb)
    out.paste(im, (0, ph))
    arr = np.asarray(out, dtype=np.float32).copy()
    band = max(12, int(h * 0.06))
    for dy in range(band):
        t = dy / float(band)
        t = t * t * (3.0 - 2.0 * t)
        y = ph + dy
        arr[y] = np.array(top_rgb, dtype=np.float32) * (1.0 - t) + arr[y] * t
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


def apply_bottom_scrim(im: Image.Image, start_frac: float = 0.84, opacity: float = 0.80) -> Image.Image:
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
    raw = Image.open(hero_ice_path).convert("RGB")
    padded = pad_top_dark_velvet(raw, pad_frac=0.09)
    base = fit_crop(padded, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
    base = draw_header_and_pills(
        base,
        badge_text="HEIRLOOM BOTANICAL FILIGREE  •  ANATOMY",
        title_text="360° OPENWORK FLORAL & GARDEN BAUBLE",
        sub_text="SCULPTED FLOWERS, VINES & WOODLAND DETAILS IN HIGH-RELIEF FILIGREE",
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

    callouts = [
        ("L", 0.32, (0.485, 0.285), "STURDY HANGING EYELET", "Fits Tree Hooks & Ribbon", (20, 202, 118)),
        ("L", 0.52, (0.345, 0.495), "HIGH-RELIEF BLOSSOMS", "Deep Dimensional Scrollwork", (232, 179, 86)),
        ("L", 0.72, (0.370, 0.690), "LIGHTWEIGHT GYROID CORE", "Hangs Straight on Branches", (20, 202, 118)),
        ("R", 0.36, (0.545, 0.350), "SCALLOPED CROWN CAP", "Integrated 1-Piece Topper", (232, 179, 86)),
        ("R", 0.55, (0.628, 0.555), "HIDDEN GARDEN MOTIFS", "Butterflies, Vines & Snails", (20, 202, 118)),
        ("R", 0.73, (0.598, 0.710), "PIERCED LATTICE SHELL", "Catches Tree Lights Cleanly", (232, 179, 86)),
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

        ld.line([(anchor_x, py_c), (elbow_x, py_c), (tx, ty)], fill=(*acc, 245), width=5)
        ld.ellipse([tx - 14, ty - 14, tx + 14, ty + 14], fill=(10, 14, 20, 220), outline=(*acc, 255), width=4)
        ld.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill=(250, 252, 255, 255))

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


def build_finish_comparison_slide(raw_print_path: Path, garland_path: Path) -> Image.Image:
    raw_im = ImageOps.exif_transpose(Image.open(raw_print_path)).convert("RGB")
    gar_im = ImageOps.exif_transpose(Image.open(garland_path)).convert("RGB")
    left_im = ImageEnhance.Contrast(fit_crop(raw_im, 1188, 1460, focus_xy=(0.50, 0.52), zoom=1.0)).enhance(1.06)
    right_im = ImageEnhance.Contrast(fit_crop(gar_im, 1188, 1460, focus_xy=(0.50, 0.50), zoom=1.0)).enhance(1.06)

    comp = Image.new("RGB", (2400, 1800), (10, 13, 18))
    comp.paste(left_im, (0, 340))
    comp.paste(right_im, (1212, 340))

    comp = draw_header_and_pills(
        comp,
        badge_text="EASY 1-PIECE PRINT  •  SILK PLA OR PAINTABLE MATTE PLA",
        title_text="RAW 3D PRINT  ->  HEIRLOOM GOLD FINISH",
        sub_text="CRISP 280K-TRIANGLE BOTANICAL RELIEF SHINES IN SILK OR METALLIC SPRAY",
        bottom_pills=["LEFT: RAW UNPAINTED PLA PRINT", "RIGHT: METALLIC GOLD TREE FINISH"],
    )
    return comp


def build_ig_cta_slide(hero_4x5_path: Path) -> Image.Image:
    bg = Image.open(hero_4x5_path).convert("RGB").filter(ImageFilter.GaussianBlur(14))
    bg = ImageEnhance.Brightness(bg).enhance(0.38)
    fg = Image.open(hero_4x5_path).convert("RGB")
    fg_crop = fit_crop(fg, 860, 860, focus_xy=(0.50, 0.53), zoom=1.22)

    canvas = bg.convert("RGBA")
    w, h = canvas.size

    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    bx0, by0 = (w - 860) // 2, 410
    cd.rounded_rectangle([bx0 - 8, by0 - 8, bx0 + 868, by0 + 868], radius=48, fill=(20, 202, 118, 255))

    mask = Image.new("L", (860, 860), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 860, 860], radius=42, fill=255)
    canvas.alpha_composite(card)
    canvas.paste(fg_crop, (bx0, by0), mask)

    f_top = load_din(42, 700, 85)
    f_big = load_din(94, 700, 84)
    f_mid = load_din(50, 700, 85)
    f_cta = load_din(54, 700, 85)
    f_sub = load_din(38, 600, 86)

    d = ImageDraw.Draw(canvas)

    def center_txt(y: int, txt: str, font: ImageFont.FreeTypeFont, fill: tuple[int, int, int, int]) -> None:
        b = font.getbbox(txt)
        tw = b[2] - b[0]
        d.text(((w - tw) // 2 - b[0], y - b[1]), txt, font=font, fill=fill)

    center_txt(95, "FREE 3D PRINTABLE FILE + .3MF PROFILE", f_top, (20, 202, 118, 255))
    center_txt(165, "PRINT HEIRLOOM HOLIDAY DECOR", f_big, (250, 252, 255, 255))
    center_txt(285, "BOTANICAL FILIGREE CHRISTMAS BAUBLE", f_mid, (232, 179, 86, 255))

    pw, ph = 1140, 136
    px0, py0 = (w - pw) // 2, 1365
    d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph // 2, fill=(20, 202, 118, 255))
    cta_txt = "DOWNLOAD FREE ON MAKERWORLD"
    cb = f_cta.getbbox(cta_txt)
    d.text(((w - (cb[2] - cb[0])) // 2 - cb[0], py0 + 38 - cb[1]), cta_txt, font=f_cta, fill=(7, 24, 15, 255))

    center_txt(1555, "Search \"@CosplayDad3D\" or Tap Link in Bio!", f_mid, (250, 252, 255, 255))
    center_txt(1640, "Bambu Lab P1S / P2S / X1C / A1  •  1-Piece Easy Print", f_sub, (190, 202, 218, 255))
    return canvas.convert("RGB")


def boomerang_stabilize_mp4(src_mp4: Path, dst_mp4: Path, t_start: float = 0.25, t_end: float = 8.75) -> None:
    """Trim clean centered window (`0.25s..8.75s`) and boomerang forward+reverse for a seamless 17s spin!"""
    vf = (
        f"[0:v]trim=start={t_start}:end={t_end},setpts=PTS-STARTPTS,split[fwd][rev];"
        f"[rev]reverse,setpts=PTS-STARTPTS[r];"
        f"[fwd][r]concat=n=2:v=1:a=0,format=yuv420p[outv]"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(src_mp4),
        "-filter_complex",
        vf,
        "-map",
        "[outv]",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "21",
        "-movflags",
        "+faststart",
        str(dst_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def encode_spin_gif(mp4_path: Path, gif_out: Path) -> None:
    """Create a smooth MakerWorld-ready (<14 MB) 640x480 12fps looping GIF from the stabilized MP4."""
    vf = "fps=12,scale=640:480:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3"
    cmd = [
        "ffmpeg",
        "-y",
        "-t",
        "8.5",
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
        "Botanical Filigree Christmas Tree Bauble Ornament",
        "Ornate Floral Lattice Holiday Bauble - Easy Print",
        "Heirloom Filigree Christmas Ornament Ball (1-Pc)",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars: {t}"

    doc = docx.Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    h1 = doc.add_heading("MW_18 — MakerWorld Copy-Paste Upload Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(16, 124, 65)

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "Everything you need is right inside this single MakerWorld_Ready/ folder — "
        "you do NOT need to browse any other folder! Open MakerWorld Upload in your browser and go top-to-bottom:"
    ).bold = True

    doc.add_heading("Section 1 — Top Upload & Raw Model File", level=2)
    b1 = [
        ("Model Type Radio:", " Original"),
        ("Drag Into Raw Model Files:", " Christmas_Ornamental_Ball_v1.stl  (right inside this folder!)"),
        ("1-Line File Note:", " Crisp 280k-triangle watertight 1-piece filigree ornament with integrated hanging eyelet."),
        ("Does this model include a Laser & Cut model?:", " No"),
    ]
    for k, v in b1:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 2 — Exact File-by-File Image Upload Map (All In This Folder)", level=2)
    map_rows = [
        ("* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg"),
        ("App cover 3:4 (Bambu Handy)", "02_Cover_App_3x4_1800x2400.jpg"),
        ("* Real life photos (Select ALL 4 — zero text!)", "03_RealLife_1_Studio_DarkHero_4x3.jpg\n04_RealLife_2_Festive_Pearl_Garland.jpg\n05_RealLife_3_Raw_Print_Detail.jpg\n05b_RealLife_4_Macro_Botanical_Filigree.jpg"),
        ("Model Pictures (Public Carousel — Select these!)", "06_Gallery_1_Feature_Callouts_4x3.jpg\n07_Gallery_2_Raw_To_Gold_Showcase_4x3.jpg\n08_Gallery_3_360_Turntable_Spin.gif\n03_RealLife_1_Studio_DarkHero_4x3.jpg\n04_RealLife_2_Festive_Pearl_Garland.jpg"),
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
        ("Tags (Copy-paste comma-separated — 100% IP-safe):", " christmas, christmas ornament, ornament, bauble, filigree, floral, botanical, holiday decor, tree ornament, winter decor, heirloom, silk pla, gift idea, festive, decorative ball"),
        ("* License (Standard Digital File License — all 4 radios):", " No  /  No  /  No  /  No (CRITICAL: set 'Only Bambu Handy?' to NO so PC Bambu Studio users can slice!)"),
        ("* Visibility:", " Public  (Tip: Toggle ON 'Join Exclusive Model Program' if only posting on MakerWorld for +10-25% bonus points!)"),
    ]
    for k, v in meta_items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(k).bold = True
        p.add_run(v)

    doc.add_heading("Section 4 — Rich-Text Description (Copy Everything Between START & END)", level=2)
    doc.add_paragraph("--- START COPY ---")

    doc.add_heading("Heirloom Botanical Filigree Christmas Bauble — 1-Piece Ready-to-Hang Holiday Ornament", level=2)
    p_lead = doc.add_paragraph(
        "Bring classic Victorian & woodland charm to your Christmas tree, holiday garland, or festive table centerpiece! "
        "This spherical bauble wraps 360 degrees of high-relief botanical scrollwork, blossoms, trailing vines, and tiny hidden garden details "
        "(butterflies and woodland snails!) around a pierced filigree core that catches fairy lights from every angle."
    )
    p_lead.runs[0].font.size = Pt(11)

    doc.add_heading("Sculpt & Printing Highlights", level=3)
    bullets_desc = [
        ("360° Botanical Openwork Relief: ", "Deep, crisp floral & garden scrollwork designed specifically to pop in Silk Gold, Copper, Silver, Dual-Color Silk, or painted Matte PLA."),
        ("1-Piece Print with Integrated Crown & Eyelet: ", "No gluing caps or hardware needed — prints as one solid sphere with a scalloped crown topper and sturdy hanging loop."),
        ("Slicer-Friendly 280k-Triangle Mesh: ", "Cleanly decimated from a 1.95M-poly studio sculpt down to 280k watertight triangles (13.35 MB) for razor-sharp detail with zero Bambu Studio lag."),
        ("Lightweight Branch-Friendly Balance: ", "At 10–12% Gyroid infill, it hangs straight on real pine or artificial tree branches without drooping."),
    ]
    for bk, bv in bullets_desc:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(bk).bold = True
        p.add_run(bv)

    doc.add_heading("Recommended Bambu Studio Print Settings", level=3)
    spec_rows = [
        ("Printer / Plate", "Bambu Lab P1S / P2S / X1C / H2S / A1 / A1 Mini (Textured PEI Plate)"),
        ("Layer Height", "0.12 mm – 0.16 mm (0.12 mm gives ultra-smooth spherical dome curves & crisp petals)"),
        ("Wall Loops", "2 – 3 walls"),
        ("Infill", "10% – 12% Gyroid (lightweight & rigid)"),
        ("Supports", "Organic Tree Supports — Touching Buildplate Only (0.20 mm Top Z-distance)"),
        ("Filament Ideas", "Silk Gold PLA, Dual-Color Silk PLA, Pearl White PLA, or Matte PLA + Metallic Gold Spray"),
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
        "\nShare a photo of your color combos on the tree in the Makes & Comments — Happy Holidays & Happy Printing! — Kevin (@CosplayDad3D)"
    ).italic = True

    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy (Purple Rocket Button in Description Toolbar)", level=3)
    p_bt = doc.add_paragraph(style="List Bullet")
    p_bt.add_run("Boost Title (<=60 chars): ").bold = True
    p_bt.add_run("Brightened Up Your Holiday Tree? Toss a Boost!")
    p_bm = doc.add_paragraph(style="List Bullet")
    p_bm.add_run("Boost Message: ").bold = True
    p_bm.add_run(
        "Thank you for printing our Heirloom Botanical Filigree Bauble! Every Boost directly supports new original "
        "@CosplayDad3D seasonal decor and prop sculpts. Post a Make of your favorite Silk PLA color!"
    )

    doc.add_heading("Section 5 — Step 3: Add Print Profile (.3MF)", level=2)
    step3 = [
        ("Upload .3MF File:", " Christmas_Ornamental_Ball_Profile.3mf  (right inside this folder!)"),
        ("Print Profile Name (<=50 chars):", " 0.16mm Heirloom Detail - Organic Tree Supports"),
        ("Print Profile Cover Photo:", " 05_RealLife_3_Raw_Print_Detail.jpg"),
        ("Print Profile Description:", " Pre-oriented 1-piece botanical filigree bauble on Textured PEI plate. 0.16mm layers, 3 walls, 10% Gyroid infill, Organic Tree Supports (buildplate only) for clean release."),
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

    h1 = doc.add_heading("MW_18 — Instagram 4:5 Carousel & Ad Copy Guide", level=1)
    h1.runs[0].font.color.rgb = RGBColor(193, 53, 132)

    p = doc.add_paragraph()
    p.add_run(
        "All 6 native 4:5 vertical files (5 crisp 1440x1800 JPGs + 1 stabilized 17s turntable spin MP4) "
        "are right inside this Instagram_Ready/ folder in exact swipe order:"
    ).bold = True

    slides = [
        "01_IG_Hero_Cover_4x5_1440x1800.jpg  (Slide 1 — Dramatic Teal & Gold filigree cover)",
        "02_IG_360_Turntable_Spin_4x5_1080x1350.mp4  (Slide 2 — Smooth 17s boomerang turntable spin)",
        "03_IG_Studio_Crystal_Ice_4x5_1440x1800.jpg  (Slide 3 — Crisp botanical & floral relief detail)",
        "04_IG_Festive_Gold_Garland_4x5_1440x1800.jpg  (Slide 4 — Metallic gold holiday pearl garland look)",
        "05_IG_Macro_Botanical_Detail_4x5_1440x1800.jpg  (Slide 5 — Up-close sculpted butterfly, vine & snail detail)",
        "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg  (Slide 6 — Free Download on MakerWorld CTA)",
    ]
    for s in slides:
        doc.add_paragraph(s, style="List Number")

    doc.add_heading("Copy-Paste Instagram Caption", level=2)
    doc.add_paragraph("--- START COPY ---")
    doc.add_paragraph(
        "3D-printed heirloom holiday filigree — right off the Bambu build plate! ✨🎄\n\n"
        "Swipe to see the spin and macro closeups: this 1-piece Christmas bauble wraps 360° of sculpted blossoms, trailing vines, and tiny hidden woodland details (spot the butterfly & snail on Slide 5!) around an openwork lattice sphere.\n\n"
        "🖨️ Free STL + Bambu Studio .3MF Print Profile are up on MakerWorld (link in bio @cosplaydad3d or search 'CosplayDad3D Botanical Filigree Bauble').\n"
        "💛 Prints in one piece with an integrated crown cap & hanging loop — gorgeous in Silk Gold PLA, Dual-Color Silk, or Matte PLA + metallic gold spray.\n\n"
        "What filament color would you print this in for your tree? 👇✨\n\n"
        "#3dprinting #bambulab #makerworld #christmasornament #holidaydecor #3dprinteddecor #filigree #silkpla #christmascrafts #makersgonnamake #cosplaydad3d"
    )
    doc.add_paragraph("--- END COPY ---")

    doc.save(out_path)


def main() -> None:
    if MW_READY.exists():
        shutil.rmtree(MW_READY)
    MW_READY.mkdir(parents=True, exist_ok=True)
    IG_READY.mkdir(parents=True, exist_ok=True)

    es_hero_dark = RP_DIR / "01_EmberStage_HERO_0deg_dark_hero_plus_4x3_2400x1800.jpg"
    es_ice = RP_DIR / "02_EmberStage_Shot02_0deg_grazing_ice_4x3_2400x1800.jpg"
    es_tealgold = RP_DIR / "03_EmberStage_Shot03_80deg_teal_and_gold_4x3_2400x1800.jpg"
    garland_src = RP_DIR / "00_Christmas_Ornamental_Ball_Gold_Pearl_Garland_Cover.jpg"
    macro_src = RP_DIR / "00b_Christmas_Ornamental_Ball_Gold_Macro_Snail_Butterfly.jpg"
    raw_src = RP_DIR / "03_Christmas_Ornamental_Ball_Raw_Print.jpg"
    mw_spin_raw = RP_DIR / "06_EmberStage_360_Spin_4x3.mp4"

    ig_hero_dark = IG_SRC_STAGE / "01_EmberStage_HERO_0deg_dark_hero_plus_4x5_1440x1800.jpg"
    ig_ice = IG_SRC_STAGE / "02_EmberStage_Shot02_0deg_grazing_ice_4x5_1440x1800.jpg"
    ig_tealgold = IG_SRC_STAGE / "03_EmberStage_Shot03_80deg_teal_and_gold_4x5_1440x1800.jpg"
    ig_spin_raw = IG_SRC_STAGE / "06_EmberStage_360_Spin_4x5.mp4"

    # First, stabilize/boomerang `06_EmberStage_360_Spin_4x3.mp4` in place so no roll-off exists anywhere!
    if mw_spin_raw.exists():
        tmp_stab_mw = MW_READY / "08b_360_Turntable_Spin_4x3.mp4"
        boomerang_stabilize_mp4(mw_spin_raw, tmp_stab_mw, t_start=0.25, t_end=8.75)
        shutil.copy2(tmp_stab_mw, mw_spin_raw)
        encode_spin_gif(tmp_stab_mw, MW_READY / "08_Gallery_3_360_Turntable_Spin.gif")

    # 1. Copy STL + .3MF straight into `MakerWorld_Ready/`
    if STL_SRC.exists():
        shutil.copy2(STL_SRC, MW_READY / STL_SRC.name)
    if BMF_SRC.exists():
        shutil.copy2(BMF_SRC, MW_READY / BMF_SRC.name)

    # 01 Web 4:3 Cover & 02 App 3:4 Cover
    hero_padded = pad_top_dark_velvet(Image.open(es_tealgold).convert("RGB"), pad_frac=0.10)
    cov_4x3_base = fit_crop(hero_padded, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.02)
    cov_4x3 = draw_header_and_pills(
        cov_4x3_base,
        badge_text="HEIRLOOM HOLIDAY DECOR  •  1-PIECE PRINT",
        title_text="BOTANICAL FILIGREE BAUBLE",
        sub_text="360° OPENWORK FLORAL & WOODLAND SCROLLWORK ORNAMENT",
        bottom_pills=["INTEGRATED HANGING LOOP", "280K CRISP STL + .3MF", "SILK PLA READY"],
    )
    cov_4x3.save(MW_READY / "01_Cover_Web_4x3_2400x1800.jpg", "JPEG", quality=95, optimize=True)

    cov_3x4_base = fit_crop(hero_padded, 1800, 2400, focus_xy=(0.50, 0.51), zoom=1.18)
    cov_3x4 = draw_header_and_pills(
        cov_3x4_base,
        badge_text="HEIRLOOM HOLIDAY ORNAMENT",
        title_text="FILIGREE BAUBLE",
        sub_text="360° OPENWORK BOTANICAL SCROLLWORK",
        bottom_pills=["1-PIECE PRINT", "STL + .3MF INCLUDED"],
    )
    cov_3x4.save(MW_READY / "02_Cover_App_3x4_1800x2400.jpg", "JPEG", quality=95, optimize=True)

    # 03-05b Clean Real-Life Photos (ZERO TEXT / ZERO LINES / UNCLIPPED!)
    Image.open(es_hero_dark).convert("RGB").save(
        MW_READY / "03_RealLife_1_Studio_DarkHero_4x3.jpg", "JPEG", quality=95, optimize=True
    )

    garland_im = ImageOps.exif_transpose(Image.open(garland_src)).convert("RGB")
    rl2 = ImageEnhance.Contrast(fit_crop(garland_im, 1800, 2400, focus_xy=(0.50, 0.50), zoom=1.0)).enhance(1.06)
    rl2.filter(ImageFilter.UnsharpMask(radius=1.2, percent=36, threshold=3)).save(
        MW_READY / "04_RealLife_2_Festive_Pearl_Garland.jpg", "JPEG", quality=95, optimize=True
    )

    raw_im = ImageOps.exif_transpose(Image.open(raw_src)).convert("RGB")
    rl3 = ImageEnhance.Contrast(fit_crop(raw_im, 1800, 2400, focus_xy=(0.50, 0.50), zoom=1.0)).enhance(1.07)
    rl3.filter(ImageFilter.UnsharpMask(radius=1.2, percent=38, threshold=3)).save(
        MW_READY / "05_RealLife_3_Raw_Print_Detail.jpg", "JPEG", quality=95, optimize=True
    )

    macro_im = ImageOps.exif_transpose(Image.open(macro_src)).convert("RGB")
    rl4 = ImageEnhance.Contrast(fit_crop(macro_im, 1800, 2400, focus_xy=(0.50, 0.50), zoom=1.0)).enhance(1.06)
    rl4.filter(ImageFilter.UnsharpMask(radius=1.2, percent=36, threshold=3)).save(
        MW_READY / "05b_RealLife_4_Macro_Botanical_Filigree.jpg", "JPEG", quality=95, optimize=True
    )

    # 06 Callouts + 07 Raw-to-Gold Comparison
    build_callout_slide(es_ice).save(MW_READY / "06_Gallery_1_Feature_Callouts_4x3.jpg", "JPEG", quality=95, optimize=True)
    build_finish_comparison_slide(raw_src, garland_src).save(
        MW_READY / "07_Gallery_2_Raw_To_Gold_Showcase_4x3.jpg", "JPEG", quality=95, optimize=True
    )
    write_makerworld_docx(MW_READY / "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    # 2. Build `Instagram_Ready/` (Matched 6-item 4:5 set + .docx, 100% flat!)
    for existing in list(IG_READY.iterdir()):
        if existing.is_file():
            existing.unlink()

    ig1_src = ig_tealgold if ig_tealgold.exists() else es_tealgold
    ig1_padded = pad_top_dark_velvet(Image.open(ig1_src).convert("RGB"), pad_frac=0.10)
    ig1_base = fit_crop(ig1_padded, 1440, 1800, focus_xy=(0.50, 0.51), zoom=1.06)
    ig1 = draw_header_and_pills(
        ig1_base,
        badge_text="HEIRLOOM 3D PRINTED DECOR",
        title_text="FILIGREE BAUBLE",
        sub_text="360° BOTANICAL & WOODLAND SCROLLWORK",
        bottom_pills=["SWIPE FOR 360° SPIN ->", "FREE STL ON MAKERWORLD"],
    )
    ig1.save(IG_READY / "01_IG_Hero_Cover_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    if ig_spin_raw.exists():
        boomerang_stabilize_mp4(
            ig_spin_raw, IG_READY / "02_IG_360_Turntable_Spin_4x5_1080x1350.mp4", t_start=0.25, t_end=8.75
        )

    ig3_src = ig_ice if ig_ice.exists() else es_ice
    Image.open(ig3_src).convert("RGB").resize((1440, 1800), Image.Resampling.LANCZOS).save(
        IG_READY / "03_IG_Studio_Crystal_Ice_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    ImageEnhance.Contrast(fit_crop(garland_im, 1440, 1800, focus_xy=(0.50, 0.50), zoom=1.0)).enhance(1.06).save(
        IG_READY / "04_IG_Festive_Gold_Garland_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    ImageEnhance.Contrast(fit_crop(macro_im, 1440, 1800, focus_xy=(0.50, 0.50), zoom=1.0)).enhance(1.06).save(
        IG_READY / "05_IG_Macro_Botanical_Detail_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True
    )

    cta_src = ig_hero_dark if ig_hero_dark.exists() else es_hero_dark
    build_ig_cta_slide(cta_src).save(IG_READY / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", "JPEG", quality=95, optimize=True)

    write_instagram_docx(IG_READY / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")

    if IG_SRC_STAGE.exists():
        shutil.rmtree(IG_SRC_STAGE)

    print("Built MW_18 MakerWorld_Ready/ and Instagram_Ready/ successfully!")


if __name__ == "__main__":
    main()
