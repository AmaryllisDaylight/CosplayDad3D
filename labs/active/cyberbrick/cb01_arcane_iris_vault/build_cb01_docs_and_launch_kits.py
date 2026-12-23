#!/usr/bin/env python3
"""
CB_01 — EmberCore Arcane Iris Vault: Story Slides, Kid-Friendly Build Guide PDF,
MakerWorld_Ready/, Instagram_Ready/ (1440x1920 3:4), and Facebook_And_Community_Ready/
======================================================================================
Strictly obeys:
  - `BUILD_GUIDE_WRITING_PLAYBOOK.md` ("Kitchen Table Dad" LEGO-style voice,
    ZERO banned CAD/engineering jargon — enforced via automated regex scan!)
  - `MAKERWORLD_READY_PLAYBOOK.md` (Stage 1 pre-photo workflow: never fakes real-print
    covers 01-05 with CAD renders; labels CAD previews honestly; builds native 1440x1920
    3:4 Instagram slides; keeps Facebook_And_Community_Ready clean & URL-free!)
  - CyberBrick 2-stage MakerWorld upload compliance (JSON configs, Control Layout Diagram,
    Step-by-Step PDF Assembly Guide, Kit-Matched BOM for ZK006 / ZK004, hidden UI trigger).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from cosplaydad.config import find_drive_root

DRIVE_ROOT = find_drive_root()
CB_ROOT = DRIVE_ROOT / "12_CyberBrick_Projects"
PROJ = CB_ROOT / "CB_01_EmberCore_Arcane_Iris_Vault"
SPECS_DIR = PROJ / "01_Concept_And_Specs"
STL_DIR = PROJ / "02_CAD_And_Exports"
MF3_DIR = PROJ / "03_Bambu_3MF_Profile"
JSON_DIR = PROJ / "04_CyberBrick_Config_JSON"
GUIDE_DIR = PROJ / "05_Assembly_Guide_PDF"
REND_DIR = PROJ / "07_CAD_Renders_And_Diagrams"
CYCLES_DIR = REND_DIR / "Cycles_Raw"
MW_DIR = PROJ / "MakerWorld_Ready"
IG_DIR = PROJ / "Instagram_Ready"
FB_DIR = PROJ / "Facebook_And_Community_Ready"

FONT_PATH = Path(r"C:\Windows\Fonts\bahnschrift.ttf")

# Banned CAD/Engineering Jargon per BUILD_GUIDE_WRITING_PLAYBOOK.md (MUST BE 0 HITS!)
BANNED_JARGON = [
    r"0\.0000",
    r"interference verified",
    r"Engineering Manual",
    r"outer race",
    r"inner race",
    r"thrust shoulder",
    r"radial clearance",
    r"equatorial",
    r"asymmetric",
    r"\btenon\b",
    r"\bmortise\b",
    r"\bseptum\b",
    r"cantilever",
    r"Z-seam",
    r"monolithic",
    r"double-shear",
    r"\bclevis\b",
    r"\bmanifold\b",
    r"\bwatertight\b",
    r"per-object override",
    r"\bArachne\b",
    r"\bGyroid\b",
    r"-Y to \+Y",
    r"Ø\d",
]

# Palette (Lamps/LED + CyberBrick Ember accent)
BG_DARK = (15, 19, 27)
CARD_BG = (24, 30, 42)
WHITE = (250, 252, 255)
MUTED = (176, 190, 210)
GOLD = (245, 200, 82)
EMBER = (255, 114, 38)
CYAN = (38, 212, 240)
MAGENTA = (244, 63, 142)
GREEN = (32, 212, 128)


def load_font(size: int, weight: int = 700, width: int = 90) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT_PATH), max(10, int(size)))
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def draw_pill(d: ImageDraw.ImageDraw, cx: int, cy: int, text: str, bg, fg, font, pad_x=28, pad_y=12):
    bb = d.textbbox((0, 0), text, font=font)
    w = (bb[2] - bb[0]) + 2 * pad_x
    h = (bb[3] - bb[1]) + 2 * pad_y
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=h // 2, fill=bg)
    d.text((x0 + pad_x, y0 + pad_y - bb[1]), text, fill=fg, font=font)


def fit_cover(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    im = im.convert("RGB")
    sw, sh = im.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    res = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - target_w) // 2
    y0 = (nh - target_h) // 2
    return res.crop((x0, y0, x0 + target_w, y0 + target_h))


def fit_contain(im: Image.Image, target_w: int, target_h: int, bg=BG_DARK) -> Image.Image:
    im = im.convert("RGB")
    sw, sh = im.size
    scale = min(target_w / sw, target_h / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    res = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), bg)
    canvas.paste(res, ((target_w - nw) // 2, (target_h - nh) // 2))
    return canvas


def scan_banned_jargon(text: str, doc_label: str) -> None:
    hits = []
    for pat in BANNED_JARGON:
        if re.search(pat, text, re.I):
            hits.append(pat)
    if hits:
        raise RuntimeError(f"BANNED JARGON FOUND in {doc_label}: {hits}")
    print(f"  [JARGON CHECK PASS] 0 banned terms in {doc_label}")


# =============================================================================
# 1. Story Slides (MakerWorld 2400x1800 4:3 + Instagram 1440x1920 3:4)
# =============================================================================
def build_story_slides() -> None:
    print("[1/4] Rendering MakerWorld (2400x1800) & Instagram (1440x1920 3:4) Story Slides...")
    MW_DIR.mkdir(parents=True, exist_ok=True)
    IG_DIR.mkdir(parents=True, exist_ok=True)

    im_closed = Image.open(CYCLES_DIR / "CB01_Hero_Closed_Blue.png")
    im_open = Image.open(CYCLES_DIR / "CB01_Hero_Open_Raised_Ember.png")
    im_open_34 = Image.open(CYCLES_DIR / "CB01_Hero_Open_Raised_Ember_3x4.png")
    im_exp_43 = Image.open(CYCLES_DIR / "CB01_Exploded_Assembly_4x3.png")
    im_exp_34 = Image.open(CYCLES_DIR / "CB01_Exploded_Assembly_3x4.png")
    im_xray = Image.open(CYCLES_DIR / "CB01_Cutaway_XRay_4x3.png")
    im_plates = Image.open(MF3_DIR / "CB_01_EmberCore_Arcane_Iris_Vault_Bambu_MultiPlate_PlateAudit_3D.jpg")

    # --- MakerWorld Slide 06: Closed -> Open Motorized Transformation (2400x1800) ---
    s06 = Image.new("RGB", (2400, 1800), BG_DARK)
    left_p = fit_cover(im_closed, 1140, 1220)
    right_p = fit_cover(im_open, 1140, 1220)
    s06.paste(left_p, (40, 320))
    s06.paste(right_p, (1220, 320))
    d = ImageDraw.Draw(s06)
    d.rectangle((0, 0, 2400, 285), fill=(18, 23, 34))
    d.line((0, 285, 2400, 285), fill=EMBER, width=6)
    draw_pill(d, 315, 66, "CYBERBRICK • 3D CAD PREVIEW", EMBER, (18, 10, 4), load_font(34, 700, 90))
    d.text((110, 112), "SEALED RELIC TO GLOWING REVEAL", fill=WHITE, font=load_font(80, 700, 86))
    d.text((110, 206), "1 Tap Opens All 6 Gold Iris Petals + Elevates Your Glowing Crystal & Ignites the Runes!", fill=GOLD, font=load_font(36, 600, 94))
    draw_pill(d, 2140, 120, "@COSPLAYDAD3D", (32, 40, 56), CYAN, load_font(34, 700, 90))

    # Border frames + state badges
    d.rectangle((40, 320, 1180, 1540), outline=CYAN, width=5)
    d.rectangle((1220, 320, 2360, 1540), outline=EMBER, width=5)
    draw_pill(d, 330, 385, "1. SEALED • DORMANT ARCANE BLUE", (14, 34, 58), CYAN, load_font(32, 700, 90))
    draw_pill(d, 1550, 385, "2. OPEN & RAISED • MOLTEN EMBER", (56, 22, 10), GOLD, load_font(32, 700, 90))
    # Center transition arrow badge
    d.ellipse((1142, 872, 1258, 988), fill=EMBER, outline=WHITE, width=5)
    d.polygon([(1180, 904), (1232, 930), (1180, 956)], fill=(18, 10, 4))

    # Bottom value pills
    pills = [
        ("ZERO SUPPORTS", GREEN),
        ("ZERO GLUE • ZERO SOLDER", CYAN),
        ("RUNS ON 1 STANDARD KIT (ZK006 / ZK004)", GOLD),
        ("PDF BUILD GUIDE + JSON INCLUDED", MAGENTA),
    ]
    px = 310
    for txt, col in pills:
        # Place neatly spaced across bottom band
        pass
    draw_pill(d, 290, 1665, "ZERO SUPPORTS • FITS A1 MINI", (22, 34, 30), GREEN, load_font(32, 700, 90), 26, 16)
    draw_pill(d, 875, 1665, "ZERO SOLDERING • ZERO GLUE", (18, 34, 42), CYAN, load_font(32, 700, 90), 26, 16)
    draw_pill(d, 1530, 1665, "1 KIT (ZK006 OR ZK004) • NO AMS", (40, 32, 16), GOLD, load_font(32, 700, 90), 26, 16)
    draw_pill(d, 2110, 1665, "PDF GUIDE + JSON", (44, 18, 34), MAGENTA, load_font(32, 700, 90), 26, 16)
    s06.save(MW_DIR / "06_Gallery_1_Closed_To_Open_Reveal_4x3.jpg", quality=95)

    # --- MakerWorld Slide 07: Annotated Exploded Parts View (2400x1800) ---
    s07 = Image.new("RGB", (2400, 1800), (12, 16, 24))
    exp_fit = fit_contain(im_exp_43, 1520, 1460, bg=(12, 16, 24))
    s07.paste(exp_fit, (440, 260))
    d = ImageDraw.Draw(s07)
    d.rectangle((0, 0, 2400, 235), fill=(18, 23, 34))
    d.line((0, 235, 2400, 235), fill=GOLD, width=5)
    draw_pill(d, 325, 58, "EXPLODED CAD BREAKDOWN", GOLD, (20, 14, 4), load_font(32, 700, 90))
    d.text((110, 100), "CLEAN SNAP & SCREW ASSEMBLY", fill=WHITE, font=load_font(76, 700, 86))
    d.text((110, 184), "Every part prints flat with zero supports — separates cleanly by color so no AMS is needed!", fill=CYAN, font=load_font(34, 600, 94))

    # Left & Right clean callout pills (non-crossing!)
    left_calls = [
        (360, GOLD, "1. ARMORED CROWN BEZEL", "Hides gears cleanly • 4 corner screws"),
        (640, GOLD, "2. 6× GOLD IRIS PETALS", "Beefy snap-in pins • flush closed top"),
        (920, GOLD, "3. MOTORIZED GEAR COLLAR", "Driven smoothly by 180° Servo (S1)"),
        (1200, CYAN, "4. GLOWING RUNE DIFFUSER", "4-wall translucent ring • 7 windows"),
        (1480, GREEN, "5. QUICK-SWAP BRAIN TRAY", "Slides out the back! Fits CB_01–CB_10"),
    ]
    for cy, col, h1, h2 in left_calls:
        d.rounded_rectangle((45, cy - 68, 560, cy + 68), radius=18, fill=CARD_BG, outline=col, width=4)
        d.text((70, cy - 48), h1, fill=col, font=load_font(31, 700, 90))
        d.text((70, cy + 4), h2, fill=WHITE, font=load_font(26, 500, 94))

    right_calls = [
        (430, EMBER, "6. 44mm ARCANE EMBER CRYSTAL", "Included glowing spire — swap for d20/ring!"),
        (740, EMBER, "7. RISING GLOW CHALICE (+66mm)", "Entire platter rises proud above Crown!"),
        (1050, GOLD, "8. DROP-IN SERVO BRIDGE & SCREW", "Easy open-air mount for 360° Servo (S2)"),
        (1360, CYAN, "9. 2-PIECE BOLTED ARMOR BASE", "Zero bridges • hollow shell + 4 lock screws"),
    ]
    for cy, col, h1, h2 in right_calls:
        d.rounded_rectangle((1820, cy - 68, 2355, cy + 68), radius=18, fill=CARD_BG, outline=col, width=4)
        d.text((1845, cy - 48), h1, fill=col, font=load_font(31, 700, 90))
        d.text((1845, cy + 4), h2, fill=WHITE, font=load_font(26, 500, 94))
    s07.save(MW_DIR / "07_Gallery_2_Exploded_QuickSwap_4x3.jpg", quality=95)

    # --- MakerWorld Slide 10: Internal Mechanics X-Ray Cutaway (2400x1800) ---
    s10 = Image.new("RGB", (2400, 1800), (12, 16, 24))
    xr_fit = fit_cover(im_xray, 2400, 1520)
    s10.paste(xr_fit, (0, 280))
    d = ImageDraw.Draw(s10)
    d.rectangle((0, 0, 2400, 280), fill=(18, 23, 34))
    d.line((0, 280, 2400, 280), fill=MAGENTA, width=5)
    draw_pill(d, 315, 64, "INSIDE LOOK • X-RAY VIEW", MAGENTA, WHITE, load_font(32, 700, 90))
    d.text((110, 110), "HOW THE INSIDE PIECES WORK TOGETHER", fill=WHITE, font=load_font(74, 700, 86))
    d.text((110, 200), "Zero tiny fragile parts — big rugged gears, self-locking lift, and reusable Quick-Swap Brain Tray", fill=GOLD, font=load_font(34, 600, 94))
    draw_pill(d, 420, 1680, "GREEN: QUICK-SWAP BRAIN & BATTERY TRAY", (16, 36, 26), GREEN, load_font(30, 700, 90))
    draw_pill(d, 1215, 1680, "GOLD: SERVO GEARS + 6-BLADE IRIS", (42, 32, 12), GOLD, load_font(30, 700, 90))
    draw_pill(d, 1985, 1680, "BLUE: RISING TREASURE LIFT", (14, 30, 52), CYAN, load_font(30, 700, 90))
    s10.save(MW_DIR / "10_Gallery_5_Internal_Mechanics_XRay_4x3.jpg", quality=95)

    # --- MakerWorld Slide 11: 6-Plate Print Layout (2400x1800) ---
    old_5p = MW_DIR / "11_Gallery_6_Bambu_5Plate_Layout_4x3.jpg"
    if old_5p.exists():
        old_5p.unlink()
    s11 = Image.new("RGB", (2400, 1800), BG_DARK)
    d = ImageDraw.Draw(s11)
    d.rectangle((0, 0, 2400, 230), fill=(18, 23, 34))
    d.line((0, 230, 2400, 230), fill=GREEN, width=5)
    draw_pill(d, 355, 58, "6 COLOR-SEPARATED PLATES", GREEN, (8, 22, 14), load_font(32, 700, 90))
    d.text((110, 100), "PRINT READY — NO SUPPORTS • NO AMS NEEDED", fill=WHITE, font=load_font(72, 700, 86))
    d.text((110, 182), "Fast 0.20 mm armor & crisp 0.16 mm gears — every piece fits A1 Mini, A1, P1S, X1C & P2S!", fill=GOLD, font=load_font(33, 600, 94))
    pl_fit = fit_contain(im_plates, 940, 1500, bg=BG_DARK)
    s11.paste(pl_fit, (60, 265))
    plate_info = [
        (WHITE, "PLATE 1 — Matte Obsidian PLA (0.20 mm)", "Upper Armor Chamber (hollow shell, 7 rune windows, zero supports)"),
        (WHITE, "PLATE 2 — Matte Obsidian PLA (0.20 mm)", "Lower Electronics Plinth (open-top tray bay, zero internal bridges)"),
        (WHITE, "PLATE 3 — Matte Obsidian PLA (0.20 mm)", "Armored Crown Bezel (prints upside-down completely flat)"),
        (CYAN, "PLATE 4 — Matte Obsidian PLA (0.20 mm)", "Drop-In Servo Bridge + Quick-Swap Brain Tray + Pedestal + Switch Plug"),
        (GOLD, "PLATE 5 — Silk Antique Gold PLA (0.16 mm)", "Iris Gear Collar + Pinion + Lead Screw + 6x Separate Iris Petals"),
        (EMBER, "PLATE 6 — Translucent White PETG / PLA", "Glowing Rune Diffuser Ring + Rising Glow Chalice + 44mm Crystal"),
    ]
    py = 285
    for col, title, desc in plate_info:
        d.rounded_rectangle((1050, py, 2340, py + 210), radius=20, fill=CARD_BG, outline=col, width=4)
        d.text((1090, py + 32), title, fill=col, font=load_font(40, 700, 90))
        d.text((1090, py + 104), desc, fill=WHITE, font=load_font(31, 500, 94))
        py += 242
    s11.save(MW_DIR / "11_Gallery_6_Bambu_6Plate_Layout_4x3.jpg", quality=95)

    # --- Instagram Native 1440x1920 (3:4) Carousel Slides 02, 03, 06 ---
    # Slide 02: Closed -> Open Reveal (3:4 Vertical Split!)
    ig2 = Image.new("RGB", (1440, 1920), BG_DARK)
    ig2.paste(fit_cover(im_closed, 1320, 720), (60, 270))
    ig2.paste(fit_cover(im_open, 1320, 760), (60, 1040))
    di = ImageDraw.Draw(ig2)
    di.rectangle((0, 0, 1440, 240), fill=(18, 23, 34))
    di.line((0, 240, 1440, 240), fill=EMBER, width=6)
    draw_pill(di, 720, 62, "CYBERBRICK • 3D CAD PREVIEW", EMBER, (18, 10, 4), load_font(34, 700, 90))
    t = "TAP TO OPEN THE VAULT"
    tb = di.textbbox((0, 0), t, font=load_font(78, 700, 86))
    di.text((720 - (tb[2] - tb[0]) // 2, 112), t, fill=WHITE, font=load_font(78, 700, 86))
    di.rectangle((60, 270, 1380, 990), outline=CYAN, width=5)
    di.rectangle((60, 1040, 1380, 1800), outline=EMBER, width=5)
    draw_pill(di, 360, 330, "SEALED • ARCANE BLUE", (14, 34, 58), CYAN, load_font(32, 700, 90))
    draw_pill(di, 385, 1100, "OPEN & RAISED • EMBER", (56, 22, 10), GOLD, load_font(32, 700, 90))
    draw_pill(di, 720, 1862, "ZERO SUPPORTS • ZERO SOLDERING • @COSPLAYDAD3D", (28, 36, 52), GOLD, load_font(30, 700, 90))
    ig2.save(IG_DIR / "02_IG_Closed_To_Open_Reveal_3x4.jpg", quality=95)

    # Slide 03: Exploded Assembly (3:4)
    ig3 = Image.new("RGB", (1440, 1920), (12, 16, 24))
    ig3.paste(fit_contain(im_exp_34, 1380, 1460, bg=(12, 16, 24)), (30, 270))
    di = ImageDraw.Draw(ig3)
    di.rectangle((0, 0, 1440, 250), fill=(18, 23, 34))
    di.line((0, 250, 1440, 250), fill=GOLD, width=6)
    draw_pill(di, 720, 62, "LIKE A MOTORIZED LEGO KIT", GOLD, (20, 14, 4), load_font(34, 700, 90))
    t = "ZERO GLUE • ZERO SOLDER"
    tb = di.textbbox((0, 0), t, font=load_font(78, 700, 86))
    di.text((720 - (tb[2] - tb[0]) // 2, 112), t, fill=WHITE, font=load_font(78, 700, 86))
    draw_pill(di, 720, 1848, "BUILT FOR YOUNG ENGINEERS IN THE MAKING • @COSPLAYDAD3D", (28, 36, 52), CYAN, load_font(29, 700, 90))
    ig3.save(IG_DIR / "03_IG_Exploded_Parts_3x4.jpg", quality=95)

    # Slide 06: MakerWorld CTA End-Card (3:4)
    ig6 = Image.new("RGB", (1440, 1920), BG_DARK)
    ig6.paste(fit_cover(im_open_34, 1440, 1920), (0, 0))
    # Dark cinematic gradient overlay for ultra-crisp CTA legibility
    overlay = Image.new("RGBA", (1440, 1920), (10, 14, 22, 175))
    ig6 = Image.alpha_composite(ig6.convert("RGBA"), overlay).convert("RGB")
    di = ImageDraw.Draw(ig6)
    draw_pill(di, 720, 340, "FREE 3D PRINT FILES ON MAKERWORLD", GREEN, (8, 22, 14), load_font(38, 700, 90), 36, 18)
    lines = [
        ("EMBERCORE", 118, WHITE),
        ("ARCANE IRIS VAULT", 96, GOLD),
        ("Powered by Bambu Lab CyberBrick", 44, CYAN),
    ]
    yy = 470
    for txt, sz, col in lines:
        f = load_font(sz, 700, 88)
        b = di.textbbox((0, 0), txt, font=f)
        di.text((720 - (b[2] - b[0]) // 2, yy), txt, fill=col, font=f)
        yy += sz + 26

    di.rounded_rectangle((120, 880, 1320, 1490), radius=32, fill=(18, 24, 36), outline=EMBER, width=5)
    feats = [
        "6 Color-Separated Print Plates (No AMS, Zero Supports)",
        "Runs on ONE Standard Kit (ZK006 Phone App or ZK004 Remote)",
        "Plug-and-Play CyberBrick JSON Config Included",
        "Kid-Friendly LEGO-Style Illustrated PDF Build Guide",
        "Reusable Quick-Swap Brain Tray for Future Builds!",
    ]
    fy = 935
    for ft in feats:
        # Draw crisp vector green checkmark circle (zero missing font glyph boxes!)
        cx_dot, cy_dot = 185, fy + 22
        di.ellipse((cx_dot - 16, cy_dot - 16, cx_dot + 16, cy_dot + 16), fill=GREEN)
        di.line([(cx_dot - 8, cy_dot), (cx_dot - 2, cy_dot + 7), (cx_dot + 9, cy_dot - 7)], fill=(8, 22, 14), width=5)
        di.text((225, fy), ft, fill=WHITE, font=load_font(35, 600, 92))
        fy += 102

    draw_pill(di, 720, 1640, "COMMENT 'IRISVAULT' FOR THE LINK!", EMBER, (18, 10, 4), load_font(44, 700, 90), 44, 22)
    t_bot = "@COSPLAYDAD3D  •  SEARCH ON MAKERWORLD"
    fb = load_font(36, 700, 92)
    bb = di.textbbox((0, 0), t_bot, font=fb)
    di.text((720 - (bb[2] - bb[0]) // 2, 1760), t_bot, fill=GOLD, font=fb)
    ig6.save(IG_DIR / "06_IG_MakerWorld_CTA_EndCard_3x4.jpg", quality=95)
    print("  [OK] Story slides written to MakerWorld_Ready/ and Instagram_Ready/")


# =============================================================================
# 2. Illustrated Kid-Friendly Build Guide + BOM (.docx + .pdf via Word COM!)
# =============================================================================
def set_cell_bg(cell, hex_color: str):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def add_callout_box(doc: Document, title: str, body_lines: List[str], fill_hex: str = "FFF4E5", border_hex: str = "E86A17"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, fill_hex)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:color="{border_hex}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:color="{border_hex}"/>'
        f'<w:left w:val="single" w:sz="24" w:color="{border_hex}"/>'
        f'<w:right w:val="single" w:sz="6" w:color="{border_hex}"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)
    p = cell.paragraphs[0]
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(11.5)
    r.font.color.rgb = RGBColor(0x1E, 0x24, 0x30)
    for ln in body_lines:
        p2 = cell.add_paragraph()
        p2.paragraph_format.space_before = Pt(2)
        p2.paragraph_format.space_after = Pt(2)
        r2 = p2.add_run(ln)
        r2.font.size = Pt(10)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def export_docx_to_pdf(docx_path: Path, pdf_path: Path) -> bool:
    ps = (
        "$word = New-Object -ComObject Word.Application; "
        "$word.Visible = $false; "
        f"$doc = $word.Documents.Open('{str(docx_path)}'); "
        f"$doc.SaveAs([ref]'{str(pdf_path)}', [ref]17); "
        "$doc.Close(); $word.Quit()"
    )
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    if r.returncode == 0 and pdf_path.exists():
        print(f"  [PDF OK] Exported via Word COM: {pdf_path.name} ({pdf_path.stat().st_size // 1024} KB)")
        return True
    print(f"  [PDF WARN] Word COM export failed: {r.stderr.strip()}")
    return False


def build_kid_friendly_build_guide() -> None:
    print("[2/4] Building 'Engineers in the Making' Illustrated Build Guide + BOM (.docx + .pdf)...")
    GUIDE_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document()

    for sec in doc.sections:
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)

    # --- PAGE 1: WELCOME COVER ---
    p_tag = doc.add_paragraph()
    rt = p_tag.add_run("@COSPLAYDAD3D  •  CYBERBRICK EASY STEP-BY-STEP BUILD GUIDE")
    rt.bold = True
    rt.font.size = Pt(10)
    rt.font.color.rgb = RGBColor(0xD9, 0x5B, 0x16)

    h1 = doc.add_heading("How to Build: EmberCore Arcane Iris Vault", level=0)
    h1.runs[0].font.color.rgb = RGBColor(0x16, 0x1D, 0x2B)

    p_intro = doc.add_paragraph()
    p_intro.add_run(
        "Welcome, young engineers in the making! Don't let the wires, gears, or electronics intimidate you — "
        "this vault goes together just like a motorized LEGO kit. There is ZERO soldering, ZERO super glue, "
        "and every plug only fits the right way. Take it one easy step at a time and test-fit each piece as you go!"
    )

    # Hero side-by-side preview image
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(MW_DIR / "06_Gallery_1_Closed_To_Open_Reveal_4x3.jpg"), width=Inches(6.8))

    add_callout_box(
        doc,
        "Before You Start — 3 Kitchen-Table Dad Rules",
        [
            "1. Keep the power switch OFF while plugging wires in (and double-check the brown wire faces 'G' on both servo plugs).",
            "2. NO GLUE! Everything snaps together or uses the tiny screws that already came inside your CyberBrick kit.",
            "3. Test-spin BOTH motors BEFORE snapping on the gold gears and top crown — it takes 30 seconds and makes alignment super easy!",
        ],
        fill_hex="FFF4E5",
        border_hex="E86A17",
    )

    # --- PAGE 2: BILL OF MATERIALS (BOM) & SIMPLE PRINT MAP ---
    doc.add_page_break()
    doc.add_heading("What You Need (Hardware & Filament)", level=1)
    doc.add_paragraph(
        "Good news: you do NOT have to hunt down a dozen random electronics parts. "
        "Every single board, servo, LED, wire, and screw comes inside ONE standard Bambu Lab CyberBrick kit! Pick your favorite way to control it:"
    )

    bom_tbl = doc.add_table(rows=1, cols=4)
    bom_tbl.style = "Table Grid"
    hdr = bom_tbl.rows[0].cells
    for c, txt in zip(hdr, ["Control Option", "Bambu Lab Maker's Supply Kit", "How You Control It", "Extra Parts Needed?"]):
        set_cell_bg(c, "1E2636")
        r = c.paragraphs[0].add_run(txt)
        r.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.size = Pt(9.5)

    bom_rows = [
        (
            "Option A (Lowest Cost — Phone Control)",
            "1x CyberBrick Standard Car Kit (ZK006)",
            "Free CyberBrick Mobile App on iOS or Android (Bluetooth)",
            "NONE! (Snap our included small blanking plug into the rear switch window.)",
        ),
        (
            "Option B (Physical Remote + Phone App)",
            "1x CyberBrick Beginner Hardware Kit (ZK004) or Ultimate Kit (ZK003)",
            "Bambu Official Standard Remote + CyberBrick Mobile App",
            "NONE! Includes the XA007 rear Power Switch and everything for the remote too.",
        ),
    ]
    for row_vals in bom_rows:
        cells = bom_tbl.add_row().cells
        for c, val in zip(cells, row_vals):
            c.paragraphs[0].add_run(val).font.size = Pt(9.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    p_parts = doc.add_paragraph()
    rp = p_parts.add_run("Exact parts you will pull out of your CyberBrick kit:")
    rp.bold = True
    parts_bullets = [
        "1x Core Board (XA003) + 1x Receiver Shield (XA004) — snap together to make the Vault Brain.",
        "1x Rechargeable 7.4V Battery (PC003) + USB Charger + 1x Power Switch (XA007 — included in ZK004/ZK003).",
        "1x 180-degree Servo (PG001) + its little HALF white arm and tiny center screw (opens & closes the 6 gold iris petals).",
        "1x 360-degree Spinning Servo (PG002) + its LONG straight white arm and tiny center screw (raises & lowers the treasure cup).",
        "1x LED Hub (XA006) + 1x 100mm 3-pin wire + 4x Glowing RGB LEDs (KB003) (lights the 7 rune windows + glowing crystal!).",
        "16x Standard M2.5x6mm kit screws + the mini 1.5mm hex driver already inside your CyberBrick box (4 for servos, 4 for Servo Bridge, 4 for side armor lock, 4 for top crown).",
    ]
    for b in parts_bullets:
        doc.add_paragraph(b, style="List Bullet").paragraph_format.space_after = Pt(2)

    doc.add_heading("Simple 6-Plate Print Map (Fast 0.20mm Armor, Zero Supports, No AMS!)", level=2)
    doc.add_paragraph("All 6 plates are pre-configured inside the Bambu Studio .3mf file (0.20 mm fast armor shells, 0.16 mm crisp gears, and 4-wall hollow diffusers) — just pick your filament color, slice, and print! Fits A1 Mini, A1, P1S, X1C, and P2S.")

    pl_tbl = doc.add_table(rows=1, cols=3)
    pl_tbl.style = "Table Grid"
    for c, txt in zip(pl_tbl.rows[0].cells, ["Plate", "Recommended Filament", "Pieces On This Plate"]):
        set_cell_bg(c, "1E2636")
        r = c.paragraphs[0].add_run(txt)
        r.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.size = Pt(9.5)

    plate_rows = [
        ("Plate 1", "Matte Black / Obsidian PLA (0.20 mm)", "Upper Armor Chamber (hollow shell with 7 glowing rune windows)"),
        ("Plate 2", "Matte Black / Obsidian PLA (0.20 mm)", "Lower Electronics Plinth (open-top tray bay — zero bridges)"),
        ("Plate 3", "Matte Black / Obsidian PLA (0.20 mm)", "Top Armored Crown (prints upside-down flat)"),
        ("Plate 4", "Matte Black / Obsidian PLA (0.20 mm)", "Drop-In Servo Bridge + Quick-Swap Brain Tray + Rising Treasure Cup + Switch Plug"),
        ("Plate 5", "Silk Antique Gold PLA (0.16 mm)", "Gold Gear Ring + Tiny Pinion Gear + Gold Lead Screw + 6x Gold Iris Petals"),
        ("Plate 6", "Translucent White / Clear PETG or PLA", "Glowing Rune Diffuser Ring + Rising Glow Chalice + 44mm Arcane Crystal (4 solid walls, 0% infill already set!)"),
    ]
    for rv in plate_rows:
        cells = pl_tbl.add_row().cells
        for c, val in zip(cells, rv):
            c.paragraphs[0].add_run(val).font.size = Pt(9.5)

    # --- PAGE 3: WIRING CHEAT SHEET & INSIDE LOOK ---
    doc.add_page_break()
    doc.add_heading("Plug-and-Play Wiring Cheat Sheet", level=1)
    doc.add_paragraph(
        "Use this map whenever you plug in your wires. Notice that every plug is shaped so it only clicks in the right way — "
        "just double-check the two servo plugs so the BROWN wire lines up with the letter 'G' on the green board!"
    )
    p_w = doc.add_paragraph()
    p_w.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_w.add_run().add_picture(str(REND_DIR / "CB01_KidFriendly_Wiring_Diagram_4x3.jpg"), width=Inches(6.6))

    doc.add_heading("How the Inside Pieces Stack Together", level=2)
    doc.add_paragraph(
        "Use this X-ray cutaway as your cheat sheet: the green Quick-Swap Brain Tray slides in at the bottom, "
        "the blue Rising Treasure Cup rides straight up the middle on its gold spinning nut, "
        "and the gold gear ring at the top smoothly swings all 6 iris petals open and shut."
    )
    p_x = doc.add_paragraph()
    p_x.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_x.add_run().add_picture(str(MW_DIR / "10_Gallery_5_Internal_Mechanics_XRay_4x3.jpg"), width=Inches(5.6))

    # --- PAGES 4-6: 6 LEGO-STYLE ILLUSTRATED ASSEMBLY STEPS ---
    doc.add_page_break()
    doc.add_heading("Easy Step-by-Step Assembly", level=1)

    steps = [
        (
            "Step 1 — Load Your Quick-Swap Brain Tray",
            CYCLES_DIR / "CB01_Step1_CoreSled.png",
            [
                "Snap the small Core Board straight onto the Receiver Shield — check that the tiny Wi-Fi antenna symbols on BOTH boards point in the SAME direction!",
                "Drop the Brain Stack into the FRONT-RIGHT square cradle of the Quick-Swap Brain Tray.",
                "Drop the blue rechargeable battery into the LEFT bay with its wire pointing toward the back-right switch.",
                "Seat the Power Switch directly behind the rear-right toggle window (or snap in the small blanking plug if you are using the ZK006 phone-only kit).",
            ],
        ),
        (
            "Step 2 — Build the Drop-In Servo Bridge & Fasten Into the Lower Plinth",
            CYCLES_DIR / "CB01_Step2_BaseAndDiffuser.png",
            [
                "Working right on the kitchen table in wide-open air, drop the 360-degree spinning servo (PG002) into the center hole of the flat Drop-In Servo Bridge and fasten with 2 kit screws.",
                "Screw the LONG straight white servo arm directly onto the PG002 shaft first (zero blind reach!), then slide the solid gold Lead Screw Spindle straight down over the white arm so it locks into its matching recessed pocket!",
                "Lower the finished Servo Bridge neatly into the recessed top rim of the Lower Electronics Plinth (letting the servo cable dangle cleanly into the open bay below) and lock it down with 4x M2.5x6 kit screws!",
            ],
        ),
        (
            "Step 3 — Clip In All 4 Stationary LEDs, Lock Upper Armor & Drop In the Glow Chalice",
            CYCLES_DIR / "CB01_Step3_ElevatorStack.png",
            [
                "Inside the hollow Upper Armor Chamber, clip the tiny LED Hub (XA006) onto its front-center cradle, snap 3 RGB LEDs into the 3 upright wall posts facing outward, and snap the 4th RGB LED into the upper front spotlight slot (ALL 4 LEDs stay stationary — ZERO moving wires!).",
                "Drop the 180-degree Iris Servo (PG001) into the upper side shelf (feeding its wire straight down) and fasten with 2 kit screws.",
                "Slide the Upper Armor Chamber straight down over the 4 alignment tabs on the Lower Plinth and lock the 4 outer corner screws (4x M2.5x6) snugly from the sides, then drop the tall white Glowing Rune Ring straight down the outer groove (open gap in back — DO NOT GLUE!).",
                "Seat the translucent Rising Glow Chalice snugly onto the dark threaded Elevator Carriage, line up their two side grooves with the left & right guide ribs inside the base, and spin the carriage down onto the gold screw!",
            ],
        ),
        (
            "Step 4 — Plug In Wires, Slide In the Brain Tray & Run a 30-Second Test!",
            CYCLES_DIR / "CB01_Step4_SlideSledRear.png",
            [
                "With Power OFF, plug the Iris Servo into Port S1, the Lift Servo into Port S2 (brown wire on 'G'!), the LED Hub's 3-pin cable into Port D1, and the Battery/Switch into Power.",
                "Slide the Quick-Swap Brain Tray smoothly forward into the back archway of the Lower Plinth until it seats flush inside the rear alcove.",
                "Flick Power ON, open the CyberBrick App (or turn on your Official Standard Remote), load our included JSON config, and pair via Bluetooth.",
                "QUICK TEST: Move the right stick/slider to CLOSED so the Iris Servo parks at home, and bump the left stick briefly to watch the Rising Treasure Cup glide smoothly up and down!",
            ],
        ),
        (
            "Step 5 — Drop In the Gold Gear Collar, Pinion & 6 Iris Petals",
            CYCLES_DIR / "CB01_Step5_IrisGearsBlades.png",
            [
                "Press the HALF white servo arm into the matching recessed pocket on the tiny gold Pinion Gear.",
                "Slide the big gold Motorized Gear Collar straight down over the center tower — DO NOT GLUE! Make sure it spins smoothly by hand.",
                "Press the tiny gold Pinion Gear straight onto the side Iris Servo shaft so its teeth mesh cleanly with the big gold gear collar, and tighten the tiny servo screw.",
                "Drop all 6 gold Iris Petals one by one around the top ring: each petal has two sturdy pins underneath — one drops into a round hole on the dark base, and the other drops into a curved slot on the gold gear ring. DO NOT GLUE!",
            ],
        ),
        (
            "Step 6 — Lock On the Armored Crown & Reveal Your Relic!",
            CYCLES_DIR / "CB01_Step6_CrownReveal.png",
            [
                "Set the Top Armored Crown straight down over the top of the vault, lining up the 4 diagonal corner screw holes.",
                "Tighten the 4 remaining M2.5x6 kit screws snugly (finger-tight is plenty — don't over-tighten!).",
                "Open the iris wide with your remote or phone app, raise the glowing chalice +66 mm straight above the top crown, place your included 44 mm translucent Arcane Crystal (or a favorite d20, ring, or mini!) on the lit platter, lower it inside, and seal the vault!",
                "Awesome job — you just built a motorized, glowing CyberBrick relic vault from scratch!",
            ],
        ),
    ]

    for idx, (st_title, st_img, bullets) in enumerate(steps):
        if idx in (2, 4):
            doc.add_page_break()
        doc.add_heading(st_title, level=2)
        p_s = doc.add_paragraph()
        p_s.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_s.add_run().add_picture(str(st_img), width=Inches(4.5))
        for bl in bullets:
            pb = doc.add_paragraph(style="List Bullet")
            pb.paragraph_format.space_after = Pt(2)
            pb.add_run(bl).font.size = Pt(10)

    # --- PAGE 7: CONTROL MAP & TROUBLESHOOTING ---
    doc.add_page_break()
    doc.add_heading("How to Drive Your Vault (Control Map)", level=1)
    p_c = doc.add_paragraph()
    p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_c.add_run().add_picture(str(REND_DIR / "CB01_Control_Layout_Diagram_4x3.jpg"), width=Inches(6.6))

    doc.add_heading("Quick Troubleshooting (If Something Acts Funny)", level=2)
    faq = [
        ("Iris opens backwards or stops half-way:", "Unscrew the tiny gold pinion gear, move the remote stick to CLOSED, twist the big gold gear ring by hand until all 6 petals close neatly, then press the pinion gear back on!"),
        ("Treasure cup spins instead of rising:", "Check that the two side grooves on the cup are sitting over the two upright guide ribs inside the base."),
        ("Lights don't turn on:", "Check that the 3-pin cable is plugged into Port D1 (not M1/M2) and the tiny white LED plugs are seated firmly in the hub."),
        ("Time to recharge:", "Just pull the Quick-Swap Brain Tray straight out the back of the vault, pop out the blue battery, and plug it into the USB charger!"),
    ]
    for q, a in faq:
        pf = doc.add_paragraph()
        pf.paragraph_format.space_after = Pt(3)
        rq = pf.add_run(q + " ")
        rq.bold = True
        pf.add_run(a)

    add_callout_box(
        doc,
        "Need a Hand? You're Never Building Alone!",
        [
            "Stuck on a step, want to share a photo of your finished vault, or have an idea for our next CyberBrick build?",
            "Drop by @CosplayDad3D Builder Support anytime at: https://cosplaydad3d.web.app",
        ],
        fill_hex="EAF7FF",
        border_hex="26A4D8",
    )

    # Verify ZERO banned jargon across the entire document text!
    full_text = "\n".join(p.text for p in doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                full_text += "\n" + cell.text
    scan_banned_jargon(full_text, "CB_01_How_To_Build_Arcane_Iris_Vault.docx")

    out_docx = GUIDE_DIR / "CB_01_How_To_Build_Arcane_Iris_Vault.docx"
    out_pdf = GUIDE_DIR / "CB_01_How_To_Build_Arcane_Iris_Vault.pdf"
    doc.save(out_docx)
    print(f"  [DOCX OK] {out_docx.name}")
    if export_docx_to_pdf(out_docx, out_pdf):
        shutil.copy2(out_pdf, MW_DIR / "12_DOC_Build_Guide_And_BOM.pdf")


# =============================================================================
# 3. MakerWorld Upload Answers (.docx) — CyberBrick-Style Stage 1 Package
# =============================================================================
def build_makerworld_upload_answers() -> None:
    print("[3/4] Building MakerWorld CyberBrick Upload Answers (.docx)...")
    audit = json.loads((SPECS_DIR / "cb01_cad_audit.json").read_text(encoding="utf-8"))

    # Strict <= 50-char title assertions
    titles = [
        "EmberCore Arcane Iris Vault - CyberBrick",
        "Motorized Arcane Iris Vault - CyberBrick",
        "CyberBrick Glowing Mechanical Iris Vault",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title exceeds 50 chars ({len(t)}): {t}"

    # Exactly 10 IP-safe, zero-brand tags
    tags = [
        "cyberbrick",
        "iris box",
        "mechanical vault",
        "motorized",
        "led lamp",
        "fantasy prop",
        "dice vault",
        "kinetic art",
        "no supports",
        "desk decor",
    ]
    assert len(tags) == 10 and len(set(tags)) == 10, "Must have exactly 10 unique tags!"

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)

    doc.add_heading("CB_01 — MakerWorld Upload Answers (CyberBrick Edition)", level=0)
    add_callout_box(
        doc,
        "STAGE 1 STATUS — PENDING PHYSICAL PRINT & LIVE HARDWARE TEST",
        [
            "DO NOT publish live yet! Slots 01–05 (Covers & Real-Life Print Photos) are intentionally held open until your CyberBrick kit arrives, you test-print & pair the JSON over Bluetooth, and shoot real EmberStage photos + a 3-second opening video/GIF.",
            "CRITICAL CYBERBRICK UPLOAD TRIGGER: On MakerWorld's Upload form, you MUST answer 'Yes (earn extra points reward)' to 'Do you have a Bambu Studio file?' to unlock the CyberBrick JSON & Control Diagram upload boxes!",
            "POST-PUBLISH WARNING: CyberBrick models undergo a manual Stage-1 review (~up to 3 business days). Editing even one word after publishing re-triggers full verification, so double-check everything before clicking Publish.",
        ],
        fill_hex="FFF1F2",
        border_hex="E11D48",
    )

    doc.add_heading("Section 1 — Top Upload & CyberBrick Trigger Settings", level=1)
    s1_lines = [
        "Model Type: Original",
        "Do you have a Bambu Studio file?: YES (earn extra points reward)  <-- REQUIRED to reveal CyberBrick fields!",
        "CyberBrick Model Checkbox / Toggle: YES (CyberBrick Compatible)",
        "CyberBrick JSON Config(s) to Attach (after live Bluetooth endpoint verify in Desktop/Mobile App):",
        "   - CB_01_Arcane_Iris_Vault_OfficialRemote_ZK004.json (Primary — Official Standard Remote + App)",
        "   - CB_01_Arcane_Iris_Vault_AppOnly_ZK006.json (Secondary — Mobile App Only, No Physical Remote)",
        "Control Layout Diagram (REQUIRED per JSON): 08_Gallery_3_Control_Layout_Diagram_4x3.jpg",
        "Assembly Guide PDF (REQUIRED): 12_DOC_Build_Guide_And_BOM.pdf",
        "Does this model include a Laser & Cut model?: No",
        "Join Exclusive Model Program: ON (100% hand-coded native Python CAD — zero AI-generated meshes!)",
        "AI-Generated (AIGC): No",
    ]
    for ln in s1_lines:
        doc.add_paragraph(ln, style="List Bullet").paragraph_format.space_after = Pt(2)

    doc.add_heading("Section 2 — File-by-File Upload Map (MakerWorld_Ready/)", level=1)
    f_tbl = doc.add_table(rows=1, cols=3)
    f_tbl.style = "Table Grid"
    for c, txt in zip(f_tbl.rows[0].cells, ["File in MakerWorld_Ready/", "MakerWorld Form Slot", "Stage Status"]):
        set_cell_bg(c, "1E2636")
        r = c.paragraphs[0].add_run(txt)
        r.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.font.size = Pt(9.5)

    file_map = [
        ("01_Cover_Web_4x3_2400x1800.jpg", "* Web/App cover 4:3", "HOLD — Stage 2 (Real lit EmberStage photo!)"),
        ("02_Cover_App_3x4_1800x2400.jpg", "App cover 3:4", "HOLD — Stage 2 (Real lit EmberStage photo!)"),
        ("03_–05_RealLife_*.jpg", "* Real life photos (min 3 clean angles + PEI plate)", "HOLD — Stage 2 (Zero text / zero overlays)"),
        ("06_Gallery_1_Closed_To_Open_Reveal_4x3.jpg", "Model Pictures (#2 swipe slide)", "READY (Labeled 3D CAD Preview)"),
        ("07_Gallery_2_Exploded_QuickSwap_4x3.jpg", "Model Pictures (#3 swipe slide)", "READY"),
        ("08_Gallery_3_Control_Layout_Diagram_4x3.jpg", "CyberBrick Control Layout Diagram + Model Pictures", "READY (Required for Review!)"),
        ("09_Gallery_4_PlugAndPlay_Wiring_4x3.jpg", "Model Pictures (Wiring Cheat Sheet)", "READY"),
        ("10_Gallery_5_Internal_Mechanics_XRay_4x3.jpg", "Model Pictures (Inside Look)", "READY"),
        ("11_Gallery_6_Bambu_6Plate_Layout_4x3.jpg", "Model Pictures (6-Plate Print Map)", "READY"),
        ("12_DOC_Build_Guide_And_BOM.pdf", "Documentation -> Assembly Guide (REQUIRED!)", "READY (Kid-Friendly LEGO-Style PDF!)"),
        ("CB_01_EmberCore_Arcane_Iris_Vault_Bambu_MultiPlate.3mf", "Step 3 -> Print Profile (.3mf)", "READY (6 Plates, 0.20mm Armor / 0.16mm Gears, 0 QA Failures, Fits A1 Mini!)"),
        ("CB_01_Arcane_Iris_Vault_OfficialRemote_ZK004.json", "CyberBrick Control Config #1", "DRAFT VALIDATED (Test on physical kit in Stage 2!)"),
        ("CB_01_Arcane_Iris_Vault_AppOnly_ZK006.json", "CyberBrick Control Config #2", "DRAFT VALIDATED (Test on physical kit in Stage 2!)"),
    ]
    for rv in file_map:
        cells = f_tbl.add_row().cells
        for c, val in zip(cells, rv):
            c.paragraphs[0].add_run(val).font.size = Pt(9.0)

    doc.add_heading("Section 3 — Model Info, Category, Tags, BOM & License", level=1)
    p_t = doc.add_paragraph()
    p_t.add_run("Model Name Options (<= 50 chars verified):").bold = True
    for i, t in enumerate(titles, 1):
        doc.add_paragraph(f"Option {i}: {t}  [{len(t)}/50 chars]", style="List Bullet")

    doc.add_paragraph("Category (Verified Live MakerWorld Taxonomy): Hobby & DIY > Electronics  (Alt: Props & Cosplays > Other Props & Cosplays  — confirm best live CyberBrick discovery slot before final click!)")
    doc.add_paragraph(f"Tags (EXACTLY 10, comma-separated): {', '.join(tags)}")
    doc.add_paragraph(
        "Maker's Supply BOM Linking (CRITICAL FOR REVIEW & COMMISSIONS): "
        "Link 'CyberBrick Beginner Hardware Kit - ZK004' (Primary, includes Official Standard Remote + Power Switch) "
        "OR 'CyberBrick Standard Car Kit - ZK006' (Phone App Only option — lowest cost). "
        "Do NOT list 15 loose SKUs when the official kit covers 100% of the build — MakerWorld reviewers enforce kit matching! "
        "Also link Bambu's 'CyberBrick Official Standard Remote' in the description for ZK004 builders."
    )
    doc.add_paragraph("License: Standard Digital File License (Adaptations: No | Commercial: No | Redistribution: No | Bambu Handy Only: No) | Visibility: Public")

    doc.add_heading("Section 4 — Copy-Paste Rich-Text Description", level=1)
    doc.add_paragraph("--- START COPY ---")
    desc_blocks = [
        "PDF BUILD GUIDE • PLUG-AND-PLAY WIRING MAP • CONTROL DIAGRAM • CYBERBRICK JSON INCLUDED!",
        "Meet the EmberCore Arcane Iris Vault — a motorized, glowing mechanical relic pedestal powered by Bambu Lab CyberBrick!",
        "At rest, it looks like a dark-armored fantasy display vault pulsing softly with arcane blue light through 7 carved rune windows. Tap one button on your phone (CyberBrick Mobile App) or Official Standard Remote and watch the magic happen:",
        "• All 6 silk-gold iris petals smoothly spiral wide open on rugged hidden gears — completely clearing the center opening.",
        "• The glowing rune windows shift from Dormant Blue to blazing Molten Ember Orange.",
        "• The illuminated inner glow chalice smoothly rises +66 mm straight out of the vault, lifting the ENTIRE glowing platter proud ABOVE the crown so the included 44 mm translucent Arcane Ember Crystal (or your own favorite d20, ring, or tabletop mini!) hovers in full 360-degree spotlight glory!",
        "BUILT FOR YOUNG ENGINEERS IN THE MAKING (ZERO SOLDERING • ZERO GLUE • ZERO MOVING WIRES!)",
        "This project was designed from the ground up so kids, parents, and first-time CyberBrick makers can build something jaw-dropping at the kitchen table without getting frustrated:",
        ("• 100% Zero Supports & No AMS Needed: Split cleanly across 6 color-grouped Bambu Studio plates (Obsidian PLA, Silk Gold PLA, and Translucent PETG/PLA). Largest piece is 161.3 x 161.3 x 153.0 mm — fits Bambu A1 Mini, A1, P1S, X1C, and P2S!"),
        "• Runs on ONE Standard CyberBrick Kit: Works 100% out of the box with either the CyberBrick Standard Car Kit (ZK006 — phone app control, lowest cost!) OR the CyberBrick Beginner Hardware Kit (ZK004 — physical Official Standard Remote + phone app). Zero extra servos, zero extension cables, zero soldering — all 4 LEDs stay 100% stationary so zero wires ever flex or pinch!",
        "• Reusable Quick-Swap Brain Tray: The Core Board, Receiver Shield, Battery, and Power Switch snap into a single tray that slides smoothly out the back archway for easy USB battery charging or swapping into future @CosplayDad3D CyberBrick builds!",
        "• Illustrated Kid-Friendly PDF Manual: Download the attached LEGO-style Step-by-Step Build Guide with color-coded wiring cheat sheet, control map, and quick troubleshooting tips.",
        "PRINT SETTINGS (ALREADY PRE-CONFIGURED IN THE .3MF):",
        "• Plates 1–4 (Obsidian Upper Chamber, Lower Plinth, Crown, Drop-In Servo Bridge, Brain Tray & Pedestal): 0.20 mm fast saved profile (3 walls, 15% infill — 4 walls / 25% on Pedestal, Zero Supports, No Brim).",
        "• Plate 5 (Silk Gold Gears, Lead Screw & 6 Separate Iris Petals): 0.16 mm crisp gear profile (4 walls, 25% infill, Zero Supports, No Brim — ultra-smooth teeth & threads!).",
        "• Plate 6 (Translucent Rune Ring, Glow Lens & Arcane Crystal): 4 solid concentric walls, 0% sparse infill, 5 mm outer brim, Zero Supports for blazing smooth light diffusion!",
    ]
    for blk in desc_blocks:
        p = doc.add_paragraph(blk)
        p.paragraph_format.space_after = Pt(4)
    doc.add_paragraph("--- END COPY ---")

    doc.add_heading("Boost Me Popup Copy", level=2)
    doc.add_paragraph("Boost Title: Loved Building This Motorized Vault? Toss a Boost! [52/60 chars]")
    doc.add_paragraph(
        "Boost Message: Thank you for supporting @CosplayDad3D! Every Boost helps fund more zero-solder, kid-friendly CyberBrick props and motorized desk relics that share our Quick-Swap Brain Tray. Post a photo of what treasure you hid inside yours!"
    )

    doc.add_heading("Section 5 — Step 3 Print Profile Answers (.3mf)", level=1)
    doc.add_paragraph("File: CB_01_EmberCore_Arcane_Iris_Vault_Bambu_MultiPlate.3mf")
    doc.add_paragraph("Print Profile Name: 6-Plate Zero-Support Kit (No AMS, Fits A1 Mini)  [47/50 chars]")
    doc.add_paragraph("Print Profile Cover Photo: 05_RealLife_3_BuildPlate_4x3.jpg (Stage 2 real PEI plate photo)")
    doc.add_paragraph(
        "Print Profile Description: 6 color-grouped plates (19 separate clickable objects, 0.20 mm global layer height with 0.16 mm on gears & lead screw, zero supports, no AMS required). "
        "Plates 1-4 Matte Obsidian PLA (3-4 walls, 15-25% infill, no brim), Plate 5 Silk Gold PLA (0.16 mm, 4 walls, 25% infill, no brim), "
        "Plate 6 Translucent White PETG/PLA (4 concentric walls, 0% infill, 5 mm outer brim). Largest part 161.3 x 161.3 x 153.0 mm — fits A1 Mini, A1, P1S, X1C, and P2S."
    )

    full_text = "\n".join(p.text for p in doc.paragraphs)
    scan_banned_jargon(full_text, "00_MAKERWORLD_UPLOAD_ANSWERS.docx")

    out_mw = MW_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(out_mw)
    print(f"  [DOCX OK] {out_mw.name}")


# =============================================================================
# 4. Instagram_Ready & Facebook_And_Community_Ready Stage-1 Guides (.docx)
# =============================================================================
def build_social_stage1_kits() -> None:
    print("[4/4] Building Instagram_Ready/ and Facebook_And_Community_Ready/ Stage-1 Docs...")
    IG_DIR.mkdir(parents=True, exist_ok=True)
    FB_DIR.mkdir(parents=True, exist_ok=True)

    # --- Instagram Post & Ad Instructions ---
    ig_doc = Document()
    ig_doc.add_heading("CB_01 — Instagram Post, Reels & Ads Guide (STAGE 1)", level=0)
    add_callout_box(
        ig_doc,
        "STAGE 1 STATUS — HOLD SLIDE 01 FOR REAL LIT EMBERSTAGE VIDEO / PHOTO",
        [
            "Slides 02–06 are ready right now in native 1440x1920 (3:4) vertical format (Instagram grid safe — zero cropped titles!).",
            "Once your CyberBrick kit lands and prints, drop your real lit open-reveal hero photo into 01_IG_Hero_3x4.jpg AND shoot a 6–10 second vertical Reel of the 6 gold iris petals opening + glowing crystal rising!",
        ],
        fill_hex="FFF4E5",
        border_hex="E86A17",
    )
    ig_doc.add_heading("15-Second Viral Reel Shot List (Shoot on EmberStage)", level=1)
    for ln in [
        "0:00–0:02 (THE HOOK): Tight dark studio shot — sealed Obsidian vault pulsing cool Arcane Blue. Hand clicks button.",
        "0:02–0:06 (THE REVEAL): Smooth macro shot as all 6 silk-gold iris petals spiral open, tall Gothic runes flare molten orange, and the ENTIRE glowing chalice + 44 mm crystal rises +66 mm proud ABOVE the top crown!",
        "0:06–0:09 (THE PROOF): Pull the Quick-Swap Brain Tray straight out the back archway to show zero soldering / plug-and-play CyberBrick!",
        "0:09–0:13 (DAD + KID MOMENT): Swap the crystal for a d20 dice or ring and seal it back inside!",
        "0:13–0:15 (CTA): End-card overlay: 'Free STL + PDF Build Guide on MakerWorld — comment IRISVAULT!'",
    ]:
        ig_doc.add_paragraph(ln, style="List Bullet")

    ig_doc.add_heading("Copy-Paste Instagram Caption", level=1)
    ig_doc.add_paragraph("--- START COPY ---")
    ig_doc.add_paragraph(
        "Built a motorized, glowing mechanical Iris Vault that snaps together like a LEGO kit — ZERO soldering, ZERO glue, and ZERO 3D print supports! 🔥⚙️\n\n"
        "One tap on your phone or CyberBrick remote spirals all 6 gold iris petals open, flips the 7 glowing rune windows from dormant blue to molten ember, and lifts your favorite d20, ring, or glowing crystal straight into the spotlight.\n\n"
        "I even included a kid-friendly step-by-step PDF Build Guide + color-coded wiring cheat sheet for young 'engineers in the making' — and it runs on ONE standard Bambu Lab CyberBrick kit (no AMS needed, fits A1 Mini!).\n\n"
        "Comment IRISVAULT below and I'll DM you the free MakerWorld files + build guide! 👇\n\n"
        "#3dprinting #bambulab #cyberbrick #makerworld #cosplayprops #3dprinted #makersgonnamake #stemkids #dnddice #cosplaydad3d"
    )
    ig_doc.add_paragraph("--- END COPY ---")
    ig_doc.add_heading("Meta Ads & Story Checklist (Complete After Publishing Live)", level=1)
    ig_doc.add_paragraph("ManyChat Comment-to-DM Keyword: IRISVAULT")
    ig_doc.add_paragraph("Desktop Meta Ads Manager ($5/day — avoids 30% iOS Boost fee): Target '3D Printing' AND ('Tabletop Games' OR 'Cosplay' OR 'STEM').")
    ig_doc.add_paragraph("Live MakerWorld URL: [PENDING PUBLISH — run stamp_makerworld_url.py after going live]")
    ig_doc.save(IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")

    # --- Facebook & Reddit Community Brag Guide (Stage 1: Zero CAD Renders in Media Slots!) ---
    fb_doc = Document()
    fb_doc.add_heading("CB_01 — Facebook Groups & Reddit Brag Guide (STAGE 1 — PENDING REAL PRINT PHOTOS)", level=0)
    add_callout_box(
        fb_doc,
        "STAGE 1 MEDIA GUARDRAIL — KEEP MEDIA SLOTS EMPTY UNTIL REAL PRINT PHOTOS ARRIVE!",
        [
            "NEVER post CAD renders or text-covered graphics to Bambu Lab / 3D printing Facebook groups or Reddit — moderators remove them as ads.",
            "Once printed and wired, drop ONLY 3–4 clean un-annotated real photos + 1 clean 8-second opening video here:",
            "  • 01_FB_Hero_RealPrint.jpg (real lit vault open on desk/EmberStage, zero text)",
            "  • 02_FB_Bambu_PEI_BuildPlate.jpg (fresh silk-gold gears & iris blades on Textured PEI plate)",
            "  • 03_FB_QuickSwap_Sled_Detail.jpg (Quick-Swap Brain Tray pulled halfway out showing tidy plug-and-play CyberBrick wires)",
            "  • 04_FB_Clean_Video.mp4 (6–10 sec clean video of the iris opening & crystal rising, zero watermarks)",
        ],
        fill_hex="FFF4E5",
        border_hex="E86A17",
    )
    fb_doc.add_heading("Variant A — Bambu Lab & CyberBrick Groups (URL-Free Body + 1st Comment)", level=1)
    fb_doc.add_paragraph("--- START COPY ---")
    fb_doc.add_paragraph(
        "Wanted to see if we could push CyberBrick beyond RC trucks — so I designed a motorized, glowing 6-blade Arcane Iris Vault that runs on one standard kit with zero soldering, zero glue, and zero supports!\n\n"
        "One tap opens the 6 silk-gold iris petals, shifts the 7 tall Gothic rune windows from cool blue to ember orange, and raises an illuminated translucent glow chalice +66 mm straight above the top crown (lifting a 44 mm crystal, d20 dice, or ring completely proud in open air!). "
        "All the CyberBrick boards and battery snap into a reusable Quick-Swap Brain Tray that slides out the back so you can charge it or move the electronics to your next build in 30 seconds.\n\n"
        "Put together a beginner/kid-friendly illustrated PDF build guide and wiring cheat sheet too so young engineers in the making can build one at the kitchen table. Happy to answer any gear or CyberBrick wiring questions!"
    )
    fb_doc.add_paragraph("--- END COPY ---")
    fb_doc.add_paragraph("1ST COMMENT BLOCK (Paste immediately after publishing live): Free .3mf, CyberBrick JSON configs, and step-by-step PDF build guide are up on MakerWorld (tap Collect / Save on mobile so it's waiting in Bambu Studio on your PC!): [LIVE_MAKERWORLD_URL]")

    fb_doc.add_heading("Variant B — Cosplay / Tabletop RPG / D&D Groups (URL-Free Body + 1st Comment)", level=1)
    fb_doc.add_paragraph("--- START COPY ---")
    fb_doc.add_paragraph(
        "Built a motorized, glowing mechanical relic vault for my desk (and to show off a favorite d20 or tabletop mini!).\n\n"
        "Tap a button and the 6 gold iris petals spiral open, the runes flare from arcane blue to molten ember, and the lit treasure platform rises right up out of the vault. "
        "Prints with zero supports and no AMS needed, and the electronics are 100% plug-and-play with zero soldering.\n\n"
        "What relic would you hide inside yours — a lucky d20, a prop ring, or a painted hero mini?"
    )
    fb_doc.add_paragraph("--- END COPY ---")

    fb_doc.add_heading("Variant C — Strict No-Link Groups & Reddit (r/BambuLab, r/3Dprinting)", level=1)
    fb_doc.add_paragraph("--- START COPY ---")
    fb_doc.add_paragraph(
        "First CyberBrick build — skipped RC cars and made a motorized 6-blade Arcane Iris Vault with a rising illuminated relic pedestal! "
        "Zero supports, zero glue, zero soldering, and all 6 plates fit an A1 Mini. "
        "Everything snaps into a rear Quick-Swap Brain Tray and runs off one standard ZK006 or ZK004 CyberBrick kit.\n\n"
        "If anyone wants to print it, search 'EmberCore Arcane Iris Vault - CyberBrick' by @CosplayDad3D on MakerWorld — the step-by-step illustrated PDF build guide and JSON configs are included free."
    )
    fb_doc.add_paragraph("--- END COPY ---")
    fb_doc.save(FB_DIR / "00_FACEBOOK_GROUP_BRAG_GUIDE.docx")
    print("  [DOCX OK] Instagram_Ready & Facebook_And_Community_Ready Stage-1 guides created.")


def main() -> None:
    build_story_slides()
    build_kid_friendly_build_guide()
    build_makerworld_upload_answers()
    build_social_stage1_kits()
    print("\n[ALL CB_01 DOCS & LAUNCH KITS COMPLETE]")


if __name__ == "__main__":
    main()
