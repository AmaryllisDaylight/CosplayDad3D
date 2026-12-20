#!/usr/bin/env python3
"""
Builds the Complete Illustrated Build Guide (.docx + .pdf), 6-Panel Studio Engineering QA Sheet,
Stage-1 Three-Folder Distribution Package (`MakerWorld_Ready/`, `Instagram_Ready/`,
`Facebook_And_Community_Ready/`), and updated `MODEL_LISTING.md` for:
  `MW_98_Genshin_Varesa_Vivid_Notions_Catalyst` (400 mm Cosplay Edition, Bambu Lab P2S + 608 Spinning Heart)

Follows `MAKERWORLD_READY_PLAYBOOK.md` Stage-1 protocol strictly:
  - Holds `01_`–`05_` Real-Print Photo/Cover slots OPEN until physical P2S print photos arrive.
  - Marks `Join Exclusive Model Program` = OFF and `AI-Generated (AIGC)` = Yes (Tripo base mesh
    policy — prevents point clawbacks while allowing full normal public downloads & Boosts!).
  - Stages `00_MAKERWORLD_UPLOAD_ANSWERS.docx`, `06_`–`10_` 2400x1800 4:3 CAD Story & P2S Plate
    slides, `12_DOC_MW98_Vivid_Notions_Build_Guide.pdf`, and both CLI-verified Bambu P2S `.3mf`
    profiles directly inside `MakerWorld_Ready/`.
  - Builds native 1440x1800 (4:5) `Instagram_Ready/` slides `02_`–`06_` + instructions doc.
  - Invokes `scripts/build_facebook_community_ready.py` for clean Stage-1 Facebook/Reddit kit.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
for _p in (SCRIPT_DIR, SCRIPT_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from path_config import find_drive_root

DRIVE_ROOT = find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_98_Genshin_Varesa_Vivid_Notions_Catalyst"
CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
PANELS_DIR = WORK_DIR / "_qa_panels"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
GUIDE_DIR = PROJ_DIR / "08_Build_Guide"
STEPS_DIR = GUIDE_DIR / "steps"
MW_DIR = PROJ_DIR / "MakerWorld_Ready"
IG_DIR = PROJ_DIR / "Instagram_Ready"

FONT_PATH = r"C:\Windows\Fonts\bahnschrift.ttf"

# Palette (Varesa Vivid Notions: Vibrant Magenta-Pink + Electric Cyan + Natlan Gold + Dark Studio)
C_EMERALD = (20, 202, 118)
C_PINK = (246, 86, 162)
C_CYAN = (32, 214, 232)
C_GOLD = (234, 184, 92)
C_DARK = (11, 14, 20)
C_CARD = (18, 23, 33)
C_WHITE = (248, 250, 253)
C_MUTED = (176, 186, 202)

RGB_CHARCOAL = RGBColor(0x1E, 0x23, 0x2B)
RGB_PINK = RGBColor(0xC8, 0x28, 0x74)
RGB_CYAN = RGBColor(0x0A, 0x7A, 0x8A)
RGB_GOLD = RGBColor(0xA6, 0x6A, 0x16)
RGB_EMERALD = RGBColor(0x0E, 0x7A, 0x46)
RGB_MUTED = RGBColor(0x55, 0x5E, 0x6A)


def load_din(size: int, weight: int = 700, width: int = 84) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def fit_crop(im: Image.Image, tw: int, th: int, focus_xy=(0.5, 0.5), zoom=1.0) -> Image.Image:
    w, h = im.size
    tr, sr = tw / th, w / h
    if sr > tr:
        ch = h / zoom
        cw = ch * tr
    else:
        cw = w / zoom
        ch = cw / tr
    cx, cy = focus_xy[0] * w, focus_xy[1] * h
    x0 = max(0, min(w - cw, cx - cw / 2))
    y0 = max(0, min(h - ch, cy - ch / 2))
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((tw, th), Image.Resampling.LANCZOS)


def draw_shadow_text(img: Image.Image, xy, text: str, font, fill=C_WHITE, anchor="mt", shadow_alpha=200, blur=10):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.text((xy[0], xy[1] + 5), text, font=font, fill=(0, 0, 0, shadow_alpha), anchor=anchor)
    overlay = overlay.filter(ImageFilter.GaussianBlur(blur))
    img_rgba = Image.alpha_composite(img.convert("RGBA"), overlay)
    d = ImageDraw.Draw(img_rgba)
    d.text(xy, text, font=font, fill=(*fill, 255), anchor=anchor)
    return img_rgba.convert("RGB")


def draw_pill(img: Image.Image, cx: int, cy: int, text: str, font, bg_rgb=C_EMERALD, fg_rgb=(7, 24, 15), border_rgb=None, pad_x=38, pad_y=14):
    d = ImageDraw.Draw(img)
    bb = d.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    rw, rh = tw + 2 * pad_x, th + 2 * pad_y
    x0, y0, x1, y1 = int(cx - rw / 2), int(cy - rh / 2), int(cx + rw / 2), int(cy + rh / 2)
    r = rh // 2
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=(*bg_rgb, 240), outline=(*(border_rgb or bg_rgb), 255), width=4 if border_rgb else 0)
    out = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    d2 = ImageDraw.Draw(out)
    d2.text((cx, cy - 2), text, font=font, fill=fg_rgb, anchor="mm")
    return out


def add_top_gradient(img: Image.Image, frac: float = 0.28, top_rgb=C_DARK) -> Image.Image:
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    h = arr.shape[0]
    gh = int(h * frac)
    alpha = np.linspace(0.92, 0.0, gh, dtype=np.float32)[:, None, None] ** 1.35
    bg = np.array(top_rgb, dtype=np.float32)[None, None, :]
    arr[:gh] = arr[:gh] * (1.0 - alpha) + bg * alpha
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def add_bottom_gradient(img: Image.Image, frac: float = 0.22, bot_rgb=C_DARK) -> Image.Image:
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    h = arr.shape[0]
    gh = int(h * frac)
    alpha = np.linspace(0.0, 0.94, gh, dtype=np.float32)[:, None, None] ** 1.35
    bg = np.array(bot_rgb, dtype=np.float32)[None, None, :]
    arr[h - gh :] = arr[h - gh :] * (1.0 - alpha) + bg * alpha
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ==============================================================================
# 1. COMPOSE 6-PANEL STUDIO QA SHEET + STAGE-1 MAKERWORLD & INSTAGRAM SLIDES
# ==============================================================================
def build_visual_packages(qa: dict, stats: dict) -> dict:
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)
    CONCEPT_DIR.mkdir(parents=True, exist_ok=True)

    im_hero = Image.open(CONCEPT_DIR / "MW_98_Hero_DarkStudio_4x3.png").convert("RGB")
    im_expl = Image.open(CONCEPT_DIR / "MW_98_Exploded_DarkStudio_4x3.png").convert("RGB")
    im_cut = Image.open(CONCEPT_DIR / "MW_98_Cutaway_608Bearing_4x3.png").convert("RGB")
    im_heart = Image.open(PANELS_DIR / "p2_heart_macro.png").convert("RGB")
    im_side = Image.open(PANELS_DIR / "p5_side_circular.png").convert("RGB")
    im_mark = Image.open(PANELS_DIR / "p6_maker_mark.png").convert("RGB")

    # --- A. 6-Panel Studio Engineering QA Sheet (2400x1600) ---
    qa6 = Image.new("RGB", (2400, 1600), C_DARK)
    tiles = [
        (im_hero, "1. FULL 400mm COSPLAY HERO ON STAND", C_PINK),
        (im_heart, "2. BRILLIANT-CUT HEART (+11.8mm 360° CLEAR)", C_PINK),
        (im_cut, "3. 180° CUTAWAY: 608 BEARING + C-CLIP", C_CYAN),
        (im_expl, "4. MODULAR BAMBU P2S KEYED KIT", C_GOLD),
        (im_side, "5. CIRCULAR CENTER HANDLE + WING DEPTH", C_CYAN),
        (im_mark, "6. STAND FRONT PLAQUE @cosplaydad3d SHIELD", C_EMERALD),
    ]
    tw, th = 760, 740
    for idx, (im_src, lbl, acc) in enumerate(tiles):
        r, c = divmod(idx, 3)
        x0, y0 = 30 + c * 790, 35 + r * 775
        crop = fit_crop(im_src, tw, th - 58)
        qa6.paste(crop, (x0, y0 + 58))
        d = ImageDraw.Draw(qa6)
        d.rectangle([x0, y0, x0 + tw, y0 + 58], fill=C_CARD)
        d.rectangle([x0, y0, x0 + tw, y0 + th], outline=acc, width=4)
        d.text((x0 + 20, y0 + 12), lbl, font=load_din(30, 700, 86), fill=acc)
    qa6_path = CONCEPT_DIR / "MW_98_Engineering_QA_6Panel.png"
    qa6.save(qa6_path, quality=95)

    cat_g = stats.get("catalyst_only_weight_g", 445.0)
    cat_hm = stats.get("catalyst_only_time_hm", "16h 30m")
    tot_g = stats.get("complete_with_stand_weight_g", 550.0)
    tot_hm = stats.get("complete_with_stand_time_hm", "19h 45m")

    saved = {}

    # --- Slide 06: Hero CAD Showcase (4:3, 2400x1800) ---
    s06 = fit_crop(im_hero, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.0)
    s06 = add_top_gradient(s06, 0.24)
    s06 = add_bottom_gradient(s06, 0.16)
    s06 = draw_pill(s06, 1200, 92, "15.75\" FULL COSPLAY SCALE  •  SPINNING CRYSTAL HEART  •  BAMBU P2S READY", load_din(36), C_EMERALD, (7, 24, 15))
    s06 = draw_shadow_text(s06, (1200, 154), "VARESA'S VIVID NOTIONS CATALYST", load_din(124), C_WHITE)
    s06 = draw_shadow_text(s06, (1200, 292), "ROUND GRIP HANDLE  •  FACETED CRYSTAL HEART  •  BONUS DISPLAY STAND", load_din(44), C_GOLD)
    s06 = draw_pill(s06, 1200, 1675, "SPINS ON A 608 SKATEBOARD BEARING  •  PRINTABLE SPINNER & STATIC PLUG INCLUDED!", load_din(34), C_CARD, C_WHITE, border_rgb=C_PINK)
    p06 = MW_DIR / "06_Gallery_1_Hero_Showcase_CAD_4x3_2400x1800.jpg"
    s06.save(p06, quality=94)
    saved["06"] = p06

    # --- Slide 07: Exploded Modular Anatomy (4:3, 2400x1800) ---
    s07 = fit_crop(im_expl, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.02)
    s07 = add_top_gradient(s07, 0.22)
    s07 = add_bottom_gradient(s07, 0.16)
    s07 = draw_pill(s07, 1200, 88, "SPLIT BY COLOR FOR EASY PRINTING  •  FITS ANY 256mm PRINTER", load_din(36), C_CYAN, (7, 24, 28))
    s07 = draw_shadow_text(s07, (1200, 150), "EASY PUZZLE-FIT COSPLAY PARTS", load_din(108), C_WHITE)
    s07 = draw_pill(s07, 620, 1670, "SHAPED PEGS & ALIGNMENT PINS (CAN'T PUT ON BACKWARDS!)", load_din(30), C_CARD, C_GOLD, border_rgb=C_GOLD)
    s07 = draw_pill(s07, 1780, 1670, "NO-SUPPORT FLAT-PRINT CRYSTAL HEART HALVES", load_din(31), C_CARD, C_PINK, border_rgb=C_PINK)
    p07 = MW_DIR / "07_Gallery_2_Exploded_Anatomy_4x3_2400x1800.jpg"
    s07.save(p07, quality=94)
    saved["07"] = p07

    # --- Slide 08: 180-deg 608 Ball Bearing Cutaway Mechanics (4:3, 2400x1800) ---
    s08 = fit_crop(im_cut, 2400, 1800, focus_xy=(0.50, 0.50), zoom=1.02)
    s08 = add_top_gradient(s08, 0.22)
    s08 = add_bottom_gradient(s08, 0.16)
    s08 = draw_pill(s08, 1200, 88, "USES 1x STANDARD 608 SKATEBOARD BEARING  •  SNAP-ON CLIP LOCKS HEART IN", load_din(34), C_PINK, C_WHITE)
    s08 = draw_shadow_text(s08, (1200, 150), "SMOOTH 360° SPINNING HEART", load_din(112), C_WHITE)
    s08 = draw_pill(s08, 560, 1670, "SPINS FREELY WITHOUT EVER RUBBING THE WINGS", load_din(30), C_CARD, C_CYAN, border_rgb=C_CYAN)
    s08 = draw_pill(s08, 1840, 1670, "NO BEARING? PRINTABLE SPINNER RING INCLUDED!", load_din(30), C_CARD, C_EMERALD, border_rgb=C_EMERALD)
    p08 = MW_DIR / "08_Gallery_3_608Bearing_Cutaway_4x3_2400x1800.jpg"
    s08.save(p08, quality=94)
    saved["08"] = p08

    # --- Slide 09: 6-Step Illustrated Assembly Storyboard (4:3, 2400x1800) ---
    s09 = Image.new("RGB", (2400, 1800), C_DARK)
    s09 = draw_pill(s09, 1200, 82, "BEGINNER-FRIENDLY ILLUSTRATED PDF BUILD GUIDE INCLUDED!", load_din(36), C_EMERALD, (7, 24, 15))
    s09 = draw_shadow_text(s09, (1200, 140), "6 EASY STEPS FROM PRINT TO COSPLAY", load_din(104), C_WHITE)
    step_meta = [
        ("STEP 1: LAY OUT PIECES & CLEAN SUPPORTS", "Step_01_Parts_Overview.png"),
        ("STEP 2: GLUE HEART ONTO SPINNING STICK", "Step_02_Assemble_Crystal_Heart.png"),
        ("STEP 3: DROP IN BEARING + SNAP C-CLIP", "Step_03_Install_608_Bearing.png"),
        ("STEP 4: JOIN HANDLE WITH 2 ALIGN PEGS", "Step_04_Join_Handle_Coupler.png"),
        ("STEP 5: ATTACH LOWER & UPPER WINGS", "Step_05_Attach_Keyed_Wings.png"),
        ("STEP 6: DISPLAY STAND & SPIN TEST!", "Step_06_Display_And_Spin.png"),
    ]
    cw, ch = 740, 625
    xs = [60, 830, 1600]
    ys = [310, 1020]
    for idx, (lbl, fn) in enumerate(step_meta):
        r, c = divmod(idx, 3)
        im_st = fit_crop(Image.open(STEPS_DIR / fn).convert("RGB"), cw, ch - 56)
        x0, y0 = xs[c], ys[r]
        s09.paste(im_st, (x0, y0 + 56))
        d9 = ImageDraw.Draw(s09)
        d9.rectangle([x0, y0, x0 + cw, y0 + 56], fill=C_CARD)
        d9.rectangle([x0, y0, x0 + cw, y0 + ch], outline=C_CYAN if idx < 5 else C_PINK, width=3)
        d9.text((x0 + 18, y0 + 11), lbl, font=load_din(30, 700, 86), fill=C_GOLD if idx < 5 else C_PINK)
    p09 = MW_DIR / "09_Gallery_4_6Step_Assembly_Guide_4x3_2400x1800.jpg"
    s09.save(p09, quality=94)
    saved["09"] = p09

    # --- Slide 10: Real Bambu Studio P2S 4-Plate Layout (2400x1800) ---
    s10 = Image.new("RGB", (2400, 1800), C_DARK)
    s10 = draw_pill(s10, 1200, 88, "CLI-VERIFIED BAMBU LAB P2S / P1S / X1C / A1 (256 x 256 x 256mm) PROFILES", load_din(35), C_EMERALD, (7, 24, 15))
    s10 = draw_shadow_text(s10, (1200, 150), "BAMBU P2S 4-PLATE COMPLETE LAYOUT", load_din(110), C_WHITE)
    s10 = draw_shadow_text(s10, (1200, 282), f"CATALYST: {cat_g:.0f}g ({cat_hm})  •  WITH DISPLAY STAND: {tot_g:.0f}g ({tot_hm})  •  0.16mm HQ", load_din(42), C_GOLD)

    tmf4 = BMF_DIR / "MW_98_Vivid_Notions_P2S_Complete_4Plate.3mf"
    plates_info = stats.get("plates_4", [])
    accents = [C_GOLD, C_CYAN, C_PINK, C_EMERALD]
    short_titles = ["PLATE 1: HANDLE + SPINNER", "PLATE 2: BOTH BIG WINGS", "PLATE 3: HEART + LOWER WINGS", "PLATE 4: DISPLAY STAND"]
    footers = [
        "Handle, Center Piece, Stick, Clips & Pegs",
        "Prints Upright for Smooth Show Surfaces",
        "No-Support Crystal Heart + Lower Wings",
        "No Supports Needed + Front Plaque",
    ]
    with zipfile.ZipFile(tmf4, "r") as zf:
        for idx in range(4):
            x0, y0 = 40 + idx * 590, 390
            cw_c, ch_c = 560, 1140
            acc = accents[idx]
            d10 = ImageDraw.Draw(s10)
            d10.rounded_rectangle([x0, y0, x0 + cw_c, y0 + ch_c], radius=22, fill=C_CARD, outline=acc, width=4)
            zname = f"Metadata/plate_{idx + 1}.png"
            if zname in zf.namelist():
                with zf.open(zname) as fp:
                    pim = Image.open(fp).convert("RGBA").resize((500, 500), Image.Resampling.LANCZOS)
                bg = Image.new("RGBA", (500, 500), (48, 54, 66, 255))
                bg.alpha_composite(pim)
                s10.paste(bg.convert("RGB"), (x0 + 30, y0 + 235))
            d10 = ImageDraw.Draw(s10)
            d10.text((x0 + cw_c // 2, y0 + 48), short_titles[idx], font=load_din(36), fill=acc, anchor="mt")
            if idx < len(plates_info):
                pi = plates_info[idx]
                sub = f"{pi['time_hm']}  •  {pi['weight_g']:.1f} g"
            else:
                sub = "0.16mm HQ P2S"
            d10.text((x0 + cw_c // 2, y0 + 115), sub, font=load_din(32, 600, 90), fill=C_WHITE, anchor="mt")
            d10.text((x0 + cw_c // 2, y0 + 820), footers[idx], font=load_din(27, 500, 88), fill=C_GOLD, anchor="mt")
            # List parts concisely
            if idx < len(plates_info):
                ptxt = "\n".join(plates_info[idx]["parts"][:5])
                if len(plates_info[idx]["parts"]) > 5:
                    ptxt += f"\n+{len(plates_info[idx]['parts']) - 5} more hardware parts"
                d10.text((x0 + 30, y0 + 895), ptxt, font=load_din(22, 400, 88), fill=C_MUTED)

    s10 = draw_pill(s10, 1200, 1650, "BONUS: COLOR-SEPARATED 5-PLATE .3MF ALSO INCLUDED (PINK / CYAN / BRONZE / CRYSTAL / STAND)", load_din(34), C_CARD, C_WHITE, border_rgb=C_EMERALD)
    p10 = MW_DIR / "10_Gallery_5_Bambu_P2S_4Plate_Layout_4x3_2400x1800.jpg"
    s10.save(p10, quality=94)
    saved["10"] = p10

    # --- Companion Native 1440x1800 (4:5) Instagram Carousel Slides (02..06; Slide 01 held for real-print photo!) ---
    ig2 = Image.new("RGB", (1440, 1800), (5, 7, 11))
    hero_ig = fit_crop(im_hero, 1440, 1340, focus_xy=(0.50, 0.50), zoom=1.0)
    ig2.paste(hero_ig, (0, 340))
    ig2 = add_top_gradient(ig2, 0.25)
    ig2 = add_bottom_gradient(ig2, 0.14)
    ig2 = draw_pill(ig2, 720, 108, "400mm COSPLAY PROP • BAMBU P2S • 608 SPINNING HEART", load_din(32), C_EMERALD, (7, 24, 15))
    ig2 = draw_shadow_text(ig2, (720, 170), "VARESA'S VIVID NOTIONS", load_din(112), C_WHITE)
    ig2 = draw_shadow_text(ig2, (720, 290), "5-STAR CATALYST PROP", load_din(82), C_GOLD)
    ig2 = draw_pill(ig2, 720, 1690, "SWIPE FOR 608 BEARING CUTAWAY & P2S SPLIT ->", load_din(32), C_CARD, C_PINK, border_rgb=C_PINK)
    ig2.save(IG_DIR / "02_IG_Hero_CAD_4x5_1440x1800.jpg", quality=93)

    ig3 = Image.new("RGB", (1440, 1800), C_DARK)
    ig3.paste(fit_crop(im_expl, 1360, 1020, focus_xy=(0.50, 0.50), zoom=1.04), (40, 360))
    ig3 = draw_pill(ig3, 720, 100, "FITS STANDARD 256mm PRINTERS • SPLIT BY COLOR", load_din(32), C_CYAN, (7, 24, 28))
    ig3 = draw_shadow_text(ig3, (720, 162), "EASY PUZZLE-FIT PARTS", load_din(96), C_WHITE)
    ig3 = draw_pill(ig3, 720, 1495, "SHAPED PEGS & ALIGN PINS (CAN'T PUT ON BACKWARDS!)", load_din(30), C_CARD, C_GOLD, border_rgb=C_GOLD)
    ig3 = draw_pill(ig3, 720, 1625, "NO-SUPPORT FACETED CRYSTAL HEART", load_din(32), C_CARD, C_PINK, border_rgb=C_PINK)
    ig3.save(IG_DIR / "03_IG_Exploded_P2S_Split_4x5_1440x1800.jpg", quality=93)

    ig4 = Image.new("RGB", (1440, 1800), C_DARK)
    ig4.paste(fit_crop(im_heart, 1340, 680, focus_xy=(0.50, 0.48), zoom=1.0), (50, 340))
    ig4.paste(fit_crop(im_cut, 1340, 680, focus_xy=(0.50, 0.52), zoom=1.18), (50, 1055))
    ig4 = draw_pill(ig4, 720, 95, "608 SKATEBOARD BEARING • SNAP-ON CLIP • NO GLUE NEEDED", load_din(30), C_PINK, C_WHITE)
    ig4 = draw_shadow_text(ig4, (720, 158), "FREE-SPINNING CRYSTAL HEART", load_din(92), C_WHITE)
    ig4 = draw_shadow_text(ig4, (720, 276), "SPINS FREELY • PRINTABLE SPINNER ALSO INCLUDED!", load_din(38), C_GOLD)
    ig4.save(IG_DIR / "04_IG_608Bearing_Cutaway_4x5_1440x1800.jpg", quality=93)

    ig5 = Image.new("RGB", (1440, 1800), C_DARK)
    ig5 = draw_pill(ig5, 720, 88, "BEGINNER-FRIENDLY PDF BUILD GUIDE INCLUDED", load_din(32), C_EMERALD, (7, 24, 15))
    ig5 = draw_shadow_text(ig5, (720, 148), "6 EASY BUILD STEPS", load_din(104), C_WHITE)
    for idx, (lbl, fn) in enumerate(step_meta):
        r, c = divmod(idx, 2)
        im_st = fit_crop(Image.open(STEPS_DIR / fn).convert("RGB"), 650, 415)
        x0, y0 = 50 + c * 690, 305 + r * 488
        ig5.paste(im_st, (x0, y0 + 48))
        d5 = ImageDraw.Draw(ig5)
        d5.rectangle([x0, y0, x0 + 650, y0 + 48], fill=C_CARD)
        d5.rectangle([x0, y0, x0 + 650, y0 + 463], outline=C_GOLD, width=3)
        d5.text((x0 + 16, y0 + 9), lbl, font=load_din(26), fill=C_GOLD)
    ig5.save(IG_DIR / "05_IG_6Step_Assembly_Grid_4x5_1440x1800.jpg", quality=93)

    ig6 = Image.new("RGB", (1440, 1800), (5, 7, 11))
    ig6.paste(fit_crop(im_hero, 1440, 1180, focus_xy=(0.50, 0.50), zoom=1.0), (0, 360))
    ig6 = add_top_gradient(ig6, 0.25)
    ig6 = add_bottom_gradient(ig6, 0.24)
    ig6 = draw_pill(ig6, 720, 110, "FREE STL + BAMBU P2S .3MF ON MAKERWORLD", load_din(34), C_EMERALD, (7, 24, 15))
    ig6 = draw_shadow_text(ig6, (720, 175), "PRINT YOUR OWN", load_din(124), C_WHITE)
    ig6 = draw_shadow_text(ig6, (720, 312), "400mm SCALE • 608 SPINNING HEART • TROPHY STAND", load_din(39), C_GOLD)
    ig6 = draw_pill(ig6, 720, 1545, "FOLLOW @COSPLAYDAD3D ON MAKERWORLD", load_din(38), C_EMERALD, (7, 24, 15))
    ig6 = draw_pill(ig6, 720, 1665, 'COMMENT "VARESA" FOR THE DIRECT LINK', load_din(36), C_CARD, C_GOLD, border_rgb=C_GOLD)
    ig6.save(IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", quality=93)

    # Copy both verified Bambu P2S .3mf profiles into MakerWorld_Ready/
    for f3mf in BMF_DIR.glob("*.3mf"):
        shutil.copy2(f3mf, MW_DIR / f3mf.name)

    return saved


# ==============================================================================
# 2. WORD STYLING & PDF CONVERSION HELPERS
# ==============================================================================
def set_cell_shading(cell, hex_color: str):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_cell_margins(cell, top=80, bottom=80, left=130, right=130):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        n = OxmlElement(f"w:{m}")
        n.set(qn("w:w"), str(val))
        n.set(qn("w:type"), "dxa")
        tcMar.append(n)
    tcPr.append(tcMar)


def add_callout(doc: Document, title: str, text: str, bg_hex="EEF7F2", border_hex="14A862", title_rgb=RGB_EMERALD):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = tbl.cell(0, 0)
    c.width = Inches(6.6)
    set_cell_shading(c, bg_hex)
    c._tc.get_or_add_tcPr().append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:top w:val="none"/><w:left w:val="single" w:sz="30" w:space="0" w:color="{border_hex}"/>'
            f'<w:bottom w:val="none"/><w:right w:val="none"/></w:tcBorders>'
        )
    )
    set_cell_margins(c, 95, 95, 170, 140)
    p = c.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    r1 = p.add_run(title + "\n")
    r1.bold = True
    r1.font.name = "Segoe UI"
    r1.font.size = Pt(10.5)
    r1.font.color.rgb = title_rgb
    r2 = p.add_run(text)
    r2.font.name = "Segoe UI"
    r2.font.size = Pt(9.5)
    r2.font.color.rgb = RGB_CHARCOAL


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], header_hex="1E232B"):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        set_cell_shading(cell, header_hex)
        set_cell_margins(cell, 75, 75, 110, 110)
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Segoe UI"
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for i, row in enumerate(rows):
        bg = "F7F9FB" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            cell = tbl.cell(i + 1, j)
            set_cell_shading(cell, bg)
            set_cell_margins(cell, 65, 65, 110, 110)
            p = cell.paragraphs[0]
            r = p.add_run(str(val))
            r.font.name = "Segoe UI"
            r.font.size = Pt(9.0)
            r.font.color.rgb = RGB_CHARCOAL
            if j == 0:
                r.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def convert_docx_to_pdf(docx_path: Path, pdf_path: Path) -> bool:
    """Convert .docx to crisp vector PDF using Microsoft Word COM (Windows)."""
    ps_cmd = (
        f"$word = New-Object -ComObject Word.Application; "
        f"$word.Visible = $false; "
        f"$doc = $word.Documents.Open('{str(docx_path)}'); "
        f"$doc.ExportAsFixedFormat('{str(pdf_path)}', 17); "
        f"$doc.Close($false); "
        f"$word.Quit()"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
    return res.returncode == 0 and pdf_path.exists() and pdf_path.stat().st_size > 10_000


# ==============================================================================
# 3. BUILD ILLUSTRATED BUILD GUIDE (.docx + .pdf)
# ==============================================================================
def build_illustrated_assembly_guide(qa: dict, stats: dict) -> tuple[Path, Path]:
    GUIDE_DIR.mkdir(parents=True, exist_ok=True)
    docx_path = GUIDE_DIR / "MW_98_Vivid_Notions_Build_Guide_And_BOM.docx"
    pdf_path = GUIDE_DIR / "MW_98_Vivid_Notions_Build_Guide_And_BOM.pdf"

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.55)
        sec.bottom_margin = Inches(0.55)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)

    # Header Banner — Warm, friendly, beginner-first (follows BUILD_GUIDE_WRITING_PLAYBOOK.md!)
    p_top = doc.add_paragraph()
    p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_tag = p_top.add_run("@COSPLAYDAD3D  •  EASY STEP-BY-STEP BUILD GUIDE\n")
    r_tag.bold = True
    r_tag.font.name = "Segoe UI"
    r_tag.font.size = Pt(10.0)
    r_tag.font.color.rgb = RGB_PINK
    r_title = p_top.add_run("How to Build: Varesa's Vivid Notions Catalyst\n")
    r_title.bold = True
    r_title.font.name = "Segoe UI"
    r_title.font.size = Pt(20)
    r_title.font.color.rgb = RGB_CHARCOAL
    r_sub = p_top.add_run("Full 15.75\" Cosplay Size  •  Spinning Crystal Heart  •  Bonus Display Stand")
    r_sub.font.name = "Segoe UI"
    r_sub.font.size = Pt(10.5)
    r_sub.font.color.rgb = RGB_MUTED

    # Hero Picture
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(CONCEPT_DIR / "MW_98_Hero_DarkStudio_4x3.png"), width=Inches(4.7))

    add_callout(
        doc,
        "NEW TO MULTI-PART 3D PRINTS? YOU'VE GOT THIS! (3 QUICK RULES)",
        "Don't let the pile of pieces intimidate you — this goes together like a big LEGO kit, and every piece is shaped so you can't put it on backwards!\n"
        "• 1. Test-fit before gluing: Slide the pieces together dry first so you know how they line up before opening the glue.\n"
        "• 2. Painting it? Paint BEFORE gluing! It's way easier to paint the wings, heart, and handle while they're separate pieces.\n"
        "• 3. NEVER glue the spinning heart pieces! Watch for the bold NO GLUE reminders in Step 3 so your heart spins smoothly.",
        bg_hex="FBF0F6", border_hex="C82874", title_rgb=RGB_PINK,
    )

    doc.add_heading("1. What You'll Need", level=2)
    add_styled_table(
        doc,
        ["Supply", "What to Grab", "How Many", "Do I Need It?"],
        [
            ["Super Glue Gel", "Any regular super glue GEL (gel won't drip everywhere while you line things up!)", "1 small bottle", "Yes — for gluing the heart & wings"],
            ["608 Skateboard Bearing", "Standard 608 bearing (the cheap, super-common skateboard/fidget spinner size)", "1 bearing", "Optional! (A 3D-printed spinner ring is included if you don't have one yet!)"],
            ["Filament (PLA / Silk)", f"About {stats.get('catalyst_only_weight_g', 542):.0f} g for the prop (or {stats.get('complete_with_stand_weight_g', 654):.0f} g with the Display Stand)", "Less than 1 roll", "Yes — pink translucent or silk PLA looks awesome for the heart!"],
        ],
    )

    doc.add_page_break()
    doc.add_heading("2. What's on Each Print Plate (Just Open & Print!)", level=2)
    friendly_plates = [
        ("Plate 1", "Handle, Center Piece, Spinning Stick, Clips & 4 Alignment Pegs", "Already set up for strong small parts + easy supports"),
        ("Plate 2", "Left & Right Big Wings", "Prints standing up so both sides look super smooth"),
        ("Plate 3", "Crystal Heart Halves & 2 Small Lower Wings", "Heart prints completely flat — zero supports on the gem!"),
        ("Plate 4", "Bonus Display Stand", "Prints flat with zero supports needed!"),
    ]
    plate_rows = []
    for i, pl in enumerate(stats.get("plates_4", [])):
        lbl, whats, note = friendly_plates[i] if i < len(friendly_plates) else (f"Plate {pl['plate_index']}", pl["plate_name"], "")
        plate_rows.append([lbl, whats, f"{pl['weight_g']:.0f} g", pl["time_hm"], note])
    add_styled_table(
        doc,
        ["Plate", "What's On It", "Filament", "Print Time", "Good to Know"],
        plate_rows,
    )

    add_callout(
        doc,
        "PRINT SETTINGS ARE ALREADY DONE FOR YOU!",
        "Just open either .3mf file in Bambu Studio and hit Print — supports, infill, and strong walls for the little spinning parts are already set up.\n"
        "• Want to print each color separately (no AMS and way less painting)? Use the included 5-Plate Color-Separated .3mf file instead!",
        bg_hex="EEF7F2", border_hex="14A862", title_rgb=RGB_EMERALD,
    )

    doc.add_heading("3. Pick Your Heart Style + Inside Cheat Sheet", level=2)
    add_callout(
        doc,
        "3 EASY WAYS TO BUILD THE HEART (ALL PARTS INCLUDED ON PLATE 1!)",
        "• Best — Real Skateboard Bearing Spin: Use 1 standard 608 bearing + the green spacer ring (08B), and snap the little C-clip into the UPPER notch on the stick.\n"
        "• No Bearing? Use the Printed Spinner (08C): Drop the smooth cyan ring (08C) in place of a bearing and snap the C-clip into the LOWER notch. Spins right off the printer!\n"
        "• Don't Want It to Spin? Use the Lock Plug (08D): Slide the purple plug (08D) onto the bottom of the exact same stick so the heart stays facing forward. You can swap it back to spinning anytime!",
        bg_hex="EEF7F2", border_hex="14A862", title_rgb=RGB_EMERALD,
    )
    p_cut = doc.add_paragraph()
    p_cut.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cut.add_run().add_picture(str(CONCEPT_DIR / "MW_98_Cutaway_608Bearing_4x3.png"), width=Inches(3.45))
    p_cap = doc.add_paragraph(
        "Inside Cheat Sheet for Steps 3 & 4: The skateboard bearing sits at the top of the center piece, the little red C-clip snaps right underneath it so the heart can never fall out, "
        "the green spacer ring sits below the bearing, and the orange connector tube + two small side pegs lock the handle straight and tight!"
    )
    p_cap.runs[0].font.size = Pt(9.2)
    p_cap.runs[0].font.color.rgb = RGB_CHARCOAL

    doc.add_page_break()
    doc.add_heading("4. Step-by-Step Assembly", level=2)
    steps_data = [
        (
            "Step 1 — Lay Out Your Pieces & Clean Up Supports",
            "Step_01_Parts_Overview.png",
            "• Pop off the tree supports from the bottom edges of the handle, center piece, and wings.\n"
            "• Find your 4 little alignment pegs (from the small hardware kit 08B) — all 4 pegs are identical! You'll use 2 for the heart and 2 for the handle.\n"
            "• Tip: Slide your pieces together once with NO glue just to see how everything fits.",
        ),
        (
            "Step 2 — Put the Crystal Heart Together",
            "Step_02_Assemble_Crystal_Heart.png",
            "• Push 2 of the little alignment pegs into the holes on one half of the Crystal Heart (07A).\n"
            "• Set the top end of the gold spinning stick (08A) into the matching cutout at the bottom point of the heart.\n"
            "• Put a thin line of super glue gel on the flat inside face and press the second heart half (07B) firmly on top.\n"
            "• Keep glue off the smooth round stick sticking out the bottom!",
        ),
        (
            "Step 3 — Put the Spinner Inside the Center Piece (NO GLUE!)",
            "Step_03_Install_608_Bearing.png",
            "• DO NOT USE GLUE IN THIS STEP so your heart can spin!\n"
            "• Push your 608 skateboard bearing straight up into the bottom hole of the center piece (02) until it stops at the top.\n"
            "• Drop the heart + spinning stick (08A) straight down through the top of the center piece and through the center hole of the bearing.\n"
            "• Flip it over, snap a little C-clip (08B) into the UPPER notch right under the bearing (this holds the heart in!), then drop the green spacer ring in underneath.\n"
            "• (Using the printed spinner 08C or no-spin lock plug 08D? Just push that piece up in place of the bearing and skip the spacer ring!)",
        ),
        (
            "Step 4 — Connect the Handle & Center Piece",
            "Step_04_Join_Handle_Coupler.png",
            "• Drop your last 2 little alignment pegs into the two small holes on the flat top of the handle (01) — these stop the pieces from sliding around while glue dries!\n"
            "• Slide the orange connector tube (08E) down into the handle until it hits the built-in stop (the wider ridge on the tube faces the front, narrower ridge faces the back).\n"
            "• Slide the center piece (02) straight down onto the connector tube and both pegs until the seam closes tight.\n"
            "• Pro tip: Glue the tube only into the handle (leave the top snug with no glue) if you ever want to open it later to swap the bearing!",
        ),
        (
            "Step 5 — Glue On the Small & Big Wings",
            "Step_05_Attach_Keyed_Wings.png",
            "• Put a dab of super glue gel on the pegs of the 2 small lower wings (05 & 06) and push them straight up into the matching holes under the big wings (03 & 04).\n"
            "• Put super glue gel on the two sturdy pegs sticking out the sides of the center piece (02) and slide both big wings straight inward until they sit flush.\n"
            "• Don't worry about mixing them up — the pegs are shaped so each wing only slides on the right way!",
        ),
        (
            "Step 6 — Give It a Spin & Show It Off!",
            "Step_06_Display_And_Spin.png",
            "• Once the glue sets, give the Crystal Heart a gentle flick — it should spin smoothly all the way around without rubbing the wings!\n"
            "• When you're not carrying it at a con, just drop the bottom of the catalyst into the Display Stand (09) — it holds your prop upright while showing off the ribbons and front plaque!",
        ),
    ]

    for idx, (st_title, st_img, st_text) in enumerate(steps_data):
        if idx == 3:
            doc.add_page_break()
        tbl = doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        c0, c1 = tbl.cell(0, 0), tbl.cell(0, 1)
        c0.width = Inches(2.65)
        c1.width = Inches(4.05)
        set_cell_margins(c0, 50, 50, 50, 90)
        set_cell_margins(c1, 50, 50, 90, 50)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.add_run().add_picture(str(STEPS_DIR / st_img), width=Inches(2.15))
        p1 = c1.paragraphs[0]
        r_t = p1.add_run(st_title + "\n")
        r_t.bold = True
        r_t.font.name = "Segoe UI"
        r_t.font.size = Pt(10.5)
        r_t.font.color.rgb = RGB_PINK if idx in (1, 2, 5) else RGB_CYAN
        r_b = p1.add_run(st_text)
        r_b.font.name = "Segoe UI"
        r_b.font.size = Pt(9.3)
        r_b.font.color.rgb = RGB_CHARCOAL
        doc.add_paragraph().paragraph_format.space_after = Pt(4)

    doc.add_page_break()
    doc.add_heading("5. Easy Color & Painting Cheat Sheet (Optional!)", level=2)
    add_styled_table(
        doc,
        ["Piece", "Varesa's Colors", "Easy Cosplay Tip"],
        [
            ["Crystal Heart (07A/07B)", "Bright Rose / Blossom Pink", "Print in Translucent Pink or Silk Pink PLA — hit it with a quick spray of gloss clear coat to make the gem faces sparkle!"],
            ["Big Upper Wings (03 & 04)", "White armor + Hot Pink (Left) & Bright Cyan (Right) tips", "Paint BEFORE gluing onto the middle! Use painter's tape along the edge or dry-brush pink/cyan fades up to the tips."],
            ["Small Lower Wings (05 & 06)", "Neon Pink (Left) & Neon Cyan (Right) with white swirl", "Print right in bright pink & cyan filament, then add a touch of white paint inside the swirl groove if you want it to pop!"],
            ["Handle & Middle (01, 02, 08A)", "Dark brown grip, antique gold/bronze trim, pink & cyan bow", "Spray dark brown or black first, then lightly dry-brush gold paint over the raised trim and handle details!"],
        ],
    )

    add_callout(
        doc,
        "STUCK OR HAVE A QUESTION? I'VE GOT YOUR BACK!",
        "If a piece feels tight or you're not sure about a step, reach out anytime on the @CosplayDad3D Builder Support page (https://cosplaydad3d.web.app) or drop a comment on MakerWorld. "
        "And if you finish your prop, please post a photo in the Makes — I love seeing your cosplays come to life!  — Kevin (@CosplayDad3D)",
        bg_hex="FBF0F6", border_hex="C82874", title_rgb=RGB_PINK,
    )

    doc.save(docx_path)
    ok_pdf = convert_docx_to_pdf(docx_path, pdf_path)
    if not ok_pdf:
        raise RuntimeError(f"Word COM PDF export failed for {docx_path}")
    mw_pdf = MW_DIR / "12_DOC_MW98_Vivid_Notions_Build_Guide.pdf"
    shutil.copy2(pdf_path, mw_pdf)
    print(f"[SAVED GUIDE] {docx_path.name} & {mw_pdf.name} ({round(mw_pdf.stat().st_size / 1024, 1)} KB)")
    return docx_path, mw_pdf


# ==============================================================================
# 4. BUILD `00_MAKERWORLD_UPLOAD_ANSWERS.docx` + `00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx`
# ==============================================================================
def build_upload_answers_and_ig_docs(qa: dict, stats: dict):
    titles = [
        "Varesa Vivid Notions Catalyst (Spinning Heart)",
        "Genshin Varesa Catalyst Prop - 608 Spinning Heart",
        "Vivid Notions 400mm Cosplay Catalyst + Stand",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.7)
        sec.right_margin = Inches(0.7)

    p = doc.add_paragraph()
    r = p.add_run("MW_98 — MAKERWORLD UPLOAD ANSWERS (STAGE 1: AWAITING REAL P2S PRINT PHOTOS FOR SLOTS 01–05)")
    r.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = RGB_PINK

    add_callout(
        doc,
        "STAGE 1 STATUS — PRINT ON YOUR P2S & DROP REAL PHOTOS INTO 01_Inbox_Drop BEFORE PUBLISHING!",
        "All 15 watertight modular STLs, BOTH CLI-verified Bambu Lab P2S .3mf profiles (4-Plate Complete + 5-Plate Color-Separated), "
        "CAD Gallery Story Slides (06–10), and the Illustrated PDF Build Guide (12_DOC) are 100% staged and ready!\n"
        "When you return from hiking: print on your P2S, snap 3+ clean real-print photos (Hero on Trophy Stand, Spinning Heart Macro, and Bambu PEI Build Plate) + a short 5-second heart-spin clip, drop into 01_Inbox_Drop, and say 'do it' to finalize Stage 2!",
        bg_hex="FBF0F6", border_hex="C82874", title_rgb=RGB_PINK,
    )

    add_callout(
        doc,
        "CRITICAL EXCLUSIVE / AIGC POLICY GUARDRAIL (PREVENTS POINT CLAWBACK!)",
        "MW_98 uses an AI-assisted Tripo base sculpt (`03_Tripo_Raw_90MB/`) heavily re-engineered in Blender + manifold3d with 100% custom hand-coded mechanical CAD (Brilliant-Cut Crystal Heart, 608 Bearing Hub, Keyed Tenons, Spine Coupler, and Trophy Stand).\n"
        "• Join Exclusive Model Program -> LEAVE OFF / UNCHECKED (MakerWorld excludes partially AI-assisted meshes from Exclusive).\n"
        "• AI-Generated (AIGC) -> YES (if prompted). Standard Public uploads with real print photos & verified .3mf profiles earn full normal download & Boost points safely!",
        bg_hex="FFF7E6", border_hex="D98218", title_rgb=RGB_GOLD,
    )

    doc.add_heading("Section 1 — Top Upload & Raw Files", level=2)
    add_styled_table(
        doc,
        ["Field", "Exact Value / Selection"],
        [
            ["Model Type", "Original"],
            ["Raw Model Files", "Upload all 15 engineered STLs from 05_Final_STL_Under500k/ (01 through 09 — DO NOT upload *_v1.stl!)"],
            ["Open Source Checkbox", "UNCHECKED"],
            ["Includes Laser & Cut Model?", "No"],
            ["Join Exclusive Model Program", "OFF / UNCHECKED (Tripo AI-assisted base mesh — standard Public release earns full normal points safely!)"],
            ["AI-Generated (AIGC)", "Yes (if prompted — note custom hand-coded mechanical 608 bearing hub, crystal heart, keyed joints & display stand in description!)"],
        ],
    )

    doc.add_heading("Section 2 — Exact File-by-File Upload Map (MakerWorld_Ready/)", level=2)
    add_styled_table(
        doc,
        ["MakerWorld Upload Slot", "File in MakerWorld_Ready/"],
        [
            ["* Web/App cover 4:3", "[PENDING STAGE 2] 01_Cover_Web_4x3_2400x1800.jpg (Real P2S print photo!)"],
            ["App cover 3:4", "[PENDING STAGE 2] 02_Cover_App_3x4_1800x2400.jpg (Real P2S vertical print cover)"],
            ["* Real life photos (3/16)", "[PENDING STAGE 2] 03_, 04_, 05_ clean un-annotated real photos (Hero, Spinning Heart Macro, Bambu PEI Plate)"],
            ["Model Pictures (Gallery)", "06_Gallery_1_Hero_Showcase_CAD_4x3_2400x1800.jpg\n07_Gallery_2_Exploded_Anatomy_4x3_2400x1800.jpg\n08_Gallery_3_608Bearing_Cutaway_4x3_2400x1800.jpg\n09_Gallery_4_6Step_Assembly_Guide_4x3_2400x1800.jpg\n10_Gallery_5_Bambu_P2S_4Plate_Layout_4x3_2400x1800.jpg"],
            ["Documentation (Assembly Guide)", "12_DOC_MW98_Vivid_Notions_Build_Guide.pdf"],
            ["Step 3 Print Profiles (.3mf)", "1) MW_98_Vivid_Notions_P2S_Complete_4Plate.3mf (Recommended Efficient 4-Plate P2S Profile)\n2) MW_98_Vivid_Notions_P2S_ColorSeparated_5Plate.3mf (Color-By-Plate Zero-AMS Pink/Cyan/Bronze/Crystal Profile)"],
        ],
    )

    doc.add_heading("Section 3 — Model Information, Tags & License", level=2)
    title_block = "\n".join([f"Option {i+1} [{len(t)}/50 chars]: {t}" for i, t in enumerate(titles)])
    tags_str = (
        "genshin impact, varesa, vivid notions, catalyst, cosplay prop, anime cosplay, natlan, "
        "spinning heart, 608 bearing, fidget prop, crystal heart, trophy stand, cosplay weapon, "
        "modular prop, bambu p2s, gaming prop, figurine, collector display, cosplaydad3d"
    )
    add_styled_table(
        doc,
        ["Field", "Copy-Paste Value"],
        [
            ["* Model Name (<= 50 chars)", title_block],
            ["* Category", "Hobby & DIY > Cosplay"],
            ["Tags", tags_str],
            ["* License", "Standard Digital File License (Adaptations: No | Commercial: No | Redistribution: No | Bambu Handy Only: No)"],
            ["* Visibility", "Public"],
        ],
    )

    doc.add_heading("Section 4 — Copy-Paste Rich-Text Description", level=2)
    doc.add_paragraph("--- START COPY ---")
    p_lead = doc.add_paragraph()
    p_lead.add_run("FULL 15.75\" COSPLAY SIZE  •  SPINNING CRYSTAL HEART  •  BONUS DISPLAY STAND & EASY PDF BUILD GUIDE!").bold = True
    doc.add_paragraph(
        "Bring Varesa's 5-Star Catalyst, Vivid Notions (Genshin Impact), to life at full handheld cosplay scale (400 mm / 15.75 in tall)! "
        "Split cleanly into easy-to-print pieces that fit standard 256 x 256 mm printers (Bambu Lab P2S, P1S, X1C, A1), complete with a sparkling faceted crystal heart that actually spins!"
    )
    doc.add_heading("Why Cosplayers Love This Prop", level=3)
    for b in [
        "Real 360° Spinning Crystal Heart (3 Ways to Build!): Uses 1 standard 608 skateboard bearing for a super-smooth spin with a snap-on C-clip so the heart can never fall out — even upside-down! Don't have a bearing yet? A 3D-printed spinner ring (08C) AND a no-spin lock plug (08D) are both included on Plate 1.",
        "Sparkling Faceted Crystal Heart (No Supports!): Splits flat right down the middle with 2 little alignment pegs so both halves print flat on the plate with crisp gem faces and zero support marks. (A 1-piece version is also included if you want to resin-print it!)",
        "Comfy Round Handle & Easy Alignment Pins: Smooth round grip that feels great in-hand at conventions, plus a sturdy center connector tube (with a built-in stop so it can't fall inside!) and 2 little alignment pegs so the handle won't slide around while gluing.",
        "Sturdy Puzzle-Fit Wings (Impossible to Put On Backwards!): Big solid pegs lock the sweeping pink & cyan wings deep into place with thick walls — plus you get BOTH an efficient 4-Plate profile AND a Color-Separated 5-Plate profile (no AMS and way less painting!).",
        "Bonus Display Stand (Zero Supports!): Clean curved stand holds the catalyst upright on your shelf or desk while keeping the hanging bow ribbons floating cleanly above the base.",
        "Beginner-Friendly Step-by-Step PDF Build Guide Included: Clear pictures and easy plain-English steps — no guesswork!",
    ]:
        doc.add_paragraph(b, style="List Bullet")

    doc.add_heading("Boost Me Popup Copy", level=3)
    add_styled_table(
        doc,
        ["Field", "Copy-Paste Text"],
        [
            ["Boost Title (<= 60 chars)", "Spinning That Crystal Heart? Toss a Boost! ✨"],
            ["Boost Message (<= 500 chars)", "Built this full-size Varesa Vivid Notions Catalyst with a real spinning crystal heart, comfy round handle, puzzle-fit wings, bonus display stand, and a beginner-friendly PDF build guide so any Genshin cosplayer can print and assemble it stress-free! If you build one, drop a photo of your prop in the Makes and consider tossing a Boost to help fuel the next cosplay build! — @CosplayDad3D"],
        ],
    )
    doc.add_paragraph("--- END COPY ---")

    mw_doc_p = MW_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(mw_doc_p)

    # --- B. Instagram Post & Ad Instructions .docx ---
    ig_doc = Document()
    ig_doc.add_heading("MW_98 — Instagram Carousel & Reel Posting Guide (Stage 1)", level=1)
    add_callout(
        ig_doc,
        "HOLD SLIDE 01 FOR YOUR REAL P2S PRINT / SPINNING HEART REEL!",
        "Slides 02–06 are native 1440x1800 (4:5) vertical slides staged in Instagram_Ready/. "
        "As soon as you finish printing and test-spinning the crystal heart, shoot a 7-second Reel flicking the heart on the 608 bearing + a crisp 4:5 Hero photo for Slide 01!",
        bg_hex="FBF0F6", border_hex="C82874", title_rgb=RGB_PINK,
    )
    ig_doc.add_heading("Copy-Paste Instagram Caption", level=2)
    ig_doc.add_paragraph("--- START COPY ---")
    ig_doc.add_paragraph(
        "Varesa's Vivid Notions Catalyst at full 15.75\" cosplay scale — with a REAL spinning crystal heart! ✨💖🩵\n\n"
        "Every piece fits easily on a standard 256mm Bambu printer, splits by color for easy painting (or zero-AMS color-by-plate printing!), "
        "spins smoothly on a cheap 608 skateboard bearing (with a printable spinner included too!), and comes with a no-support display stand + beginner-friendly PDF build guide!\n\n"
        "Comment \"VARESA\" and I'll send you the direct MakerWorld link! 👇\n\n"
        "#genshinimpact #varesa #vividnotions #genshincosplay #cosplayprop #3dprintedcosplay #bambulab #bambulabp2s #3dprinting #makerworld #cosplaydad3d"
    )
    ig_doc.add_paragraph("--- END COPY ---")
    ig_doc.save(IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")
    print(f"[SAVED DOCS] {mw_doc_p.name} & 00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")


# ==============================================================================
# 5. UPDATE `MODEL_LISTING.md`
# ==============================================================================
def update_model_listing(qa: dict, stats: dict) -> None:
    ext = qa["assembled_extents_mm"]
    cat_g = stats.get("catalyst_only_weight_g", 445.0)
    cat_hm = stats.get("catalyst_only_time_hm", "16h 30m")
    tot_g = stats.get("complete_with_stand_weight_g", 550.0)
    tot_hm = stats.get("complete_with_stand_time_hm", "19h 45m")

    plate_lines = []
    for pl in stats.get("plates_4", []):
        plate_lines.append(f"| Plate {pl['plate_index']} | {pl['plate_name']} | `{pl['weight_g']:.1f} g` | `{pl['time_hm']}` |")

    md = f"""# MW_98 — Genshin Impact: Varesa's *Vivid Notions* 5-Star Catalyst (400 mm P2S Modular Edition + 608 Spinning Crystal Heart)

- **Project Folder**: `MW_98_Genshin_Varesa_Vivid_Notions_Catalyst`
- **Character / Franchise**: Varesa (*Genshin Impact* — Collective of Plenty, Natlan)
- **Weapon**: **Vivid Notions** (5-Star Signature Catalyst)
- **Pipeline Stage**: **Stage 1 Complete — Full 400 mm Modular P2S Kit, 608 Spinning Heart Rig, Bonus Trophy Stand, Verified Bambu P2S `.3mf` Profiles, Cycles Studio Renders, Illustrated PDF Build Guide & Three-Folder Stage-1 Package** (Awaiting physical P2S print photos for Stage 2!)
- **Assembled Dimensions**: `{ext[0]} × {ext[1]} × {ext[2]} mm` (`15.75" × 11.7" × 2.7"`)
- **Gold-Master `v1.stl` Integrity**: Locked read-only (`SHA-256: {qa['gold_master_v1_sha256']}` — untouched!)
- **Source Raw Mesh**: `03_Tripo_Raw_90MB/Genshin_Varesa_Vivid_Notions_Catalyst_Tripo_Raw_5M.stl` (`4,940,742` tris — AIGC / Non-Exclusive standard MakerWorld upload!)

---

## Key Engineering Upgrades Over Raw `v1.stl`
1. **True Circular Center Column**: Eliminated Tripo's flattened oblong front-to-back squeeze on JUST the center column — handle grip (`Z = 112..165 mm`) and spindle collar now measure `Dy/Wx = 1.00 ± 0.02` (`~35–38 mm` ergonomic circular grip!).
2. **Un-Smooshed Sweeping Wings**: Flared upper wings outward to match official *Vivid Notions* artwork while enriching upper blade 3D depth (`+22–32%`) and sturdy lower swirl-wing bevels (`+30%`), unlocking **`+{qa['heart_360deg_min_wing_clearance_mm']} mm` minimum radial clearance** all the way around `360°`!
3. **Brand-New Brilliant-Cut Faceted Crystal Heart (`76 × 66 × 42 mm`)**: Replaced Tripo's lumpy low-poly acorn with a razor-sharp symmetric faceted gemstone heart split cleanly on the `Y = 0` equatorial girdle for **100% support-free flat printing** (`07A` + `07B` + alignment pins, plus optional 1-piece `07C`).
4. **Universal `608` Ball Bearing Spinning Heart Rig (ONE Spindle, 3 Swappable Modes + Future-Motor Ready)**:
   - Unobstructed continuous `Ø22.54 mm` bore (`+0.27 mm/side` thumb-press fit + 4 Z-seam relief flutes) inside `02_Crossguard_Bearing_Hub` (`45°` self-supporting outer-race ceiling, `Ø7.56 mm` spindle journal `-0.22 mm/side` hand-slip with axial Z-seam flat, `45°` self-supporting inner-race thrust cone = zero drag!).
   - Dual C-clip grooves supporting `1× 608 + 7 mm spacer` OR `2× 608` stacked, PLUS drop-in **Zero-Hardware Printable Rotary Bushing (`08C`)** AND **Static Lock Bushing (`08D`)** locking the exact same `08A` spindle!
   - Asymmetric outward-keyed Handle Spine Coupler (`08E`) with hard `Z = 144 mm` floor stop inside `01_Handle` (`Ø16 mm` future N20 motor tunnel below) + **2 anti-slide Handle-to-Hub alignment dowel pins** on `Z = 172 mm`!
5. **Bambu Lab P2S Modular Breakdown (`<= 226.5 mm` max part size)**: Solid integral male keyed wing spars on `02_Hub` mating into deep `8–11 mm`-walled enclosed female mortises in `03`/`04` (`15/15` STLs `open=0, nm=0, deg=0`, `22/22` pairwise collisions `= 0.0000 mm³`, **`13/13` rigid-body insertion trajectories `= 0.0000 mm³`**, `360°` rotor sweep `= 0.0000 mm³`!).
6. **Bonus Natlan Trophy Display Stand (`09`)**: Mathematically zero-overhang (`0` downward faces above the build plate, zero supports!) curved horseshoe museum cradle floating the bottom bow ribbons cleanly above an unobstructed front collector plaque debossed with the official **`@cosplaydad3d` 26×23.4 mm Primary Armorer's Shield**.

---

## Verified Bambu Lab P2S Print Metrics (`0.16 mm High Quality`, `0.4 mm` Nozzle)

| Plate | 4-Plate Complete Profile (`MW_98_Vivid_Notions_P2S_Complete_4Plate.3mf`) | Weight | Print Time |
| :--- | :--- | :--- | :--- |
{chr(10).join(plate_lines)}
| **Catalyst Only** | **Plates 1 – 3** | **`{cat_g:.1f} g`** | **`{cat_hm}`** |
| **Complete + Stand** | **Plates 1 – 4** | **`{tot_g:.1f} g`** | **`{tot_hm}`** |

*(Also included: `MW_98_Vivid_Notions_P2S_ColorSeparated_5Plate.3mf` separating Bronze Core, Left Pink Wings, Right Cyan Wings, Crystal Heart, and Obsidian Stand onto single-color plates!)*

---

## Stage-1 Deliverables Checklist
- [x] `05_Final_STL_Under500k/`: `15` watertight, QA-verified modular STLs (`01` through `09`, `0` defects) + untouched Gold-Master `v1.stl`
- [x] `06_Bambu_3MF_Profile/`: `2` CLI-verified native Bambu Lab P2S `.3mf` profiles (4-Plate Complete + 5-Plate Color-Separated)
- [x] `02_Paint_And_Finish_Concepts/`: 4 Cycles GPU studio renders (`Hero`, `Exploded`, `180° 608 Cutaway`, `6-Panel Engineering QA`)
- [x] `08_Build_Guide/`: Illustrated Word (`.docx`) & PDF (`.pdf`) Build Guide + 6 step-by-step Cycles diagrams
- [x] `MakerWorld_Ready/`, `Instagram_Ready/`, `Facebook_And_Community_Ready/`: Full Stage-1 Three-Folder package (awaiting real P2S print photos for Stage 2!)
"""
    (PROJ_DIR / "MODEL_LISTING.md").write_text(md, encoding="utf-8")
    print("[UPDATED] MODEL_LISTING.md")


def main() -> None:
    qa = json.loads((WORK_DIR / "mw98_qa_report.json").read_text(encoding="utf-8"))
    stats = json.loads((WORK_DIR / "mw98_bambu_slice_stats.json").read_text(encoding="utf-8"))

    build_visual_packages(qa, stats)
    build_illustrated_assembly_guide(qa, stats)
    build_upload_answers_and_ig_docs(qa, stats)
    update_model_listing(qa, stats)

    # Build clean Stage-1 Facebook_And_Community_Ready/ via standard workspace script
    fb_script = SCRIPT_DIR.parent / "build_facebook_community_ready.py"
    if not fb_script.exists():
        fb_script = SCRIPT_DIR / "build_facebook_community_ready.py"
    if fb_script.exists():
        res = subprocess.run(
            [sys.executable, str(fb_script), "MW_98", "--archetype", "cosplay_led"],
            capture_output=True,
            text=True,
        )
        print(f"[FB KIT rc={res.returncode}]", res.stdout.strip().splitlines()[-1] if res.stdout.strip() else res.stderr.strip())

    print("\n=== ALL MW_98 DOCS, GUIDES & STAGE-1 PACKAGES COMPLETE! ===")


if __name__ == "__main__":
    main()
