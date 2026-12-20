#!/usr/bin/env python3
"""
Builds the Complete Teen-Friendly Illustrated Build Guide (`.docx` + `.pdf`), Stage-1
`MakerWorld_Primed/` Package, Native `4:5` (`1440x1800`) Stage-1 `Instagram_Ready/` Kit,
Stage-1 `Facebook_And_Community_Ready/` Guide, and Technical `MODEL_LISTING.md` for:
  `MW_225_High_Rise_Invasion_Sniper_Mask` (`@CosplayDad3D`)

STRICT GUARDRAILS ENFORCED:
  1. Plain-English Beginner/Teen Voice (`BUILD_GUIDE_WRITING_PLAYBOOK.md`):
     Scans 100% of customer Build Guide & MakerWorld Description text against banned engineering
     jargon tokens and asserts 0 hits before exporting!
  2. Zero-Fake Honesty (`MakerWorld_Primed/` Stage-1):
     NEVER creates `01_`–`05_` fake covers or `MakerWorld_Ready/` without physical print photos.
     Explicitly badges all CAD preview slides `"3D CAD PREVIEW • 100% PARAMETRIC FDM"`.
  3. Strict IP Safety:
     Asserts ZERO forbidden IP tokens (e.g. "netflix", "disney", etc.) in titles, tags, or copy,
     and asserts `len(title) <= 50` for all 3 MakerWorld SEO titles.
  4. Exclusive Model Program Eligible:
     100% hand-coded programmatic CAD (NO Tripo / NO AI mesh) -> `Exclusive = ON`, `AIGC = No`.
"""

from __future__ import annotations

import cosplaydad  # noqa: F401 — enables cosplaydad.* & legacy compat imports

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import path_config

DRIVE_ROOT = path_config.find_drive_root()
PROJ_DIR = DRIVE_ROOT / "04_MakerWorld_Models" / "MW_225_High_Rise_Invasion_Sniper_Mask"
CONCEPT_DIR = PROJ_DIR / "02_Paint_And_Finish_Concepts"
WORK_DIR = PROJ_DIR / "04_Blender_Working"
THUMBS_DIR = WORK_DIR / "_plate_thumbs"
STL_DIR = PROJ_DIR / "05_Final_STL_Under500k"
BMF_DIR = PROJ_DIR / "06_Bambu_3MF_Profile"
GUIDE_DIR = PROJ_DIR / "08_Build_Guide"
STEPS_DIR = GUIDE_DIR / "steps"
PRIMED_DIR = PROJ_DIR / "MakerWorld_Primed"
IG_DIR = PROJ_DIR / "Instagram_Ready"

FONT_DIN = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_SEGOE = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SEGOE_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"

# Category Accent Palette: Cosplay Props = Electric Cyan (#22D3EE) + Dark Charcoal Studio
C_BG_TOP = (15, 20, 29)
C_BG_BOT = (9, 12, 18)
C_CARD = (20, 26, 38)
C_BORDER = (46, 58, 78)
C_CYAN = (34, 211, 238)
C_CYAN_LIGHT = (103, 232, 249)
C_CYAN_DARK = (5, 24, 32)
C_GOLD = (242, 192, 92)
C_EMERALD = (20, 202, 118)
C_WHITE = (248, 250, 253)
C_MUTED = (168, 180, 198)

RGB_DARK = RGBColor(0x1B, 0x22, 0x2C)
RGB_CYAN = RGBColor(0x0B, 0x7A, 0x8E)
RGB_EMERALD = RGBColor(0x0E, 0x7A, 0x46)
RGB_GOLD = RGBColor(0x9A, 0x62, 0x10)
RGB_MUTED = RGBColor(0x52, 0x5E, 0x6E)
RGB_RED = RGBColor(0xB8, 0x22, 0x2A)

# Strict Jargon Banlist from BUILD_GUIDE_WRITING_PLAYBOOK.md (MUST be 0 hits in Teen Build Guide!)
BANNED_GUIDE_JARGON = [
    "engineering manual",
    "interference verified",
    "0.0000",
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
    "per-object override",
    "arachne",
    "gyroid",
    "-y to +y",
    "topological",
    "genus",
    "footman",
    "bullnose",
    "superellipse",
    "mm³",
    "mm^3",
]

BANNED_IP_TOKENS = [
    "netflix",
    "disney",
    "warhammer",
    "citadel",
    "marvel",
    "nintendo",
    "pokemon",
    "arcane",
]


def load_din(size: int, weight: int = 700, width: int = 86) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_DIN, size)
    try:
        f.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return f


def load_ui(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_SEGOE_BOLD if bold else FONT_SEGOE, size)


def assert_clean_text(text: str, label: str, check_jargon: bool = False) -> None:
    low = text.lower()
    for tok in BANNED_IP_TOKENS:
        if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", low):
            raise ValueError(f"Forbidden IP token '{tok}' found in {label}!")
    if check_jargon:
        for j in BANNED_GUIDE_JARGON:
            if j in low:
                raise ValueError(f"Banned engineering jargon '{j}' found in beginner {label}!")


# ---------------------------------------------------------------------------
# Pillow Graphics Helpers (2400x1800 4:3 Primed Slides + 1440x1800 4:5 IG)
# ---------------------------------------------------------------------------

def make_studio_bg(w: int, h: int) -> Image.Image:
    im = Image.new("RGB", (w, h), C_BG_BOT)
    draw = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(C_BG_TOP[0] * (1 - t) + C_BG_BOT[0] * t)
        g = int(C_BG_TOP[1] * (1 - t) + C_BG_BOT[1] * t)
        b = int(C_BG_TOP[2] * (1 - t) + C_BG_BOT[2] * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    return im


def draw_pill(draw: ImageDraw.ImageDraw, cx: int, cy: int, text: str, font, fill, text_fill, pad_x=28, pad_y=12, outline=None, outline_w=3):
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x0 = cx - tw // 2 - pad_x
    y0 = cy - th // 2 - pad_y
    x1 = cx + tw // 2 + pad_x
    y1 = cy + th // 2 + pad_y
    r = (y1 - y0) // 2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill, outline=outline, width=outline_w if outline else 0)
    draw.text((cx, cy), text, fill=text_fill, font=font, anchor="mm")
    return (x0, y0, x1, y1)


def fit_cover(im: Image.Image, tw: int, th: int, focus=(0.5, 0.5), zoom=1.0) -> Image.Image:
    w, h = im.size
    tr, sr = tw / th, w / h
    if sr > tr:
        ch = h / zoom
        cw = ch * tr
    else:
        cw = w / zoom
        ch = cw / tr
    cx, cy = focus[0] * w, focus[1] * h
    x0 = max(0.0, min(w - cw, cx - cw / 2.0))
    y0 = max(0.0, min(h - ch, cy - ch / 2.0))
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((tw, th), Image.Resampling.LANCZOS)


def draw_header_bar(canvas: Image.Image, badge: str, title: str, subtitle: str, accent=C_CYAN):
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)
    is_tall = h > w
    top_y = 76 if not is_tall else 90
    f_badge = load_din(30 if not is_tall else 28, weight=700, width=88)
    f_title = load_din(84 if not is_tall else 72, weight=700, width=84)
    f_sub = load_din(38 if not is_tall else 32, weight=600, width=88)

    draw_pill(draw, w // 2, top_y, badge, f_badge, fill=accent, text_fill=C_CYAN_DARK, pad_x=30, pad_y=11)
    draw.text((w // 2, top_y + (76 if not is_tall else 72)), title, fill=C_WHITE, font=f_title, anchor="mm")
    draw.text((w // 2, top_y + (136 if not is_tall else 128)), subtitle, fill=C_CYAN_LIGHT, font=f_sub, anchor="mm")


def draw_footer_pills(canvas: Image.Image, items: list[str], y_center: int | None = None):
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)
    yc = y_center if y_center is not None else h - 98
    f_p = load_din(30 if w >= 2000 else 24, weight=700, width=86)
    gap = 24 if w >= 2000 else 16
    widths = []
    for t in items:
        bb = draw.textbbox((0, 0), t, font=f_p)
        widths.append((bb[2] - bb[0]) + (52 if w >= 2000 else 36))
    total_w = sum(widths) + gap * (len(items) - 1)
    cur_x = (w - total_w) // 2
    for t, pw in zip(items, widths):
        draw_pill(draw, cur_x + pw // 2, yc, t, f_p, fill=(14, 19, 28), text_fill=C_WHITE, pad_x=(26 if w >= 2000 else 18), pad_y=12, outline=C_CYAN, outline_w=3)
        cur_x += pw + gap


def build_primed_gallery_slides(slice_stats: list[dict]) -> dict[str, Path]:
    """Generates all 4 high-impact 2400x1800 4:3 CAD Story Slides inside `MakerWorld_Primed/`."""
    PRIMED_DIR.mkdir(parents=True, exist_ok=True)
    out = {}

    hero_img = Image.open(CONCEPT_DIR / "MW225_Hero_BothEditions_4x3.png").convert("RGB")
    expl_img = Image.open(CONCEPT_DIR / "MW225_Exploded_Anatomy_4x3.png").convert("RGB")
    man_img = Image.open(CONCEPT_DIR / "MW225_Mannequin_3Q_4Strap_4x3.png").convert("RGB")
    back_img = Image.open(CONCEPT_DIR / "MW225_InnerBack_Details_4x3.png").convert("RGB")

    # -----------------------------------------------------------------------
    # Slide 06: Hero Both Editions Side-by-Side (4-Strap Custom vs 5-Strap Classic)
    # -----------------------------------------------------------------------
    s6 = make_studio_bg(2400, 1800)
    # Direct 1:1 un-cropped placement (nudged cleanly below header bar!) so ZERO mask edges ever clip!
    hero_scaled = hero_img.resize((2260, 1695), Image.Resampling.LANCZOS)
    s6.paste(hero_scaled, (70, 58))
    overlay = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(0, 265):
        a = int(245 * (1.0 - y / 265.0) ** 1.3)
        od.line([(0, y), (2400, y)], fill=(12, 16, 24, a))
    for y in range(1520, 1800):
        a = int(245 * ((y - 1520) / 280.0) ** 1.2)
        od.line([(0, y), (2400, y)], fill=(10, 13, 20, a))
    s6 = Image.alpha_composite(s6.convert("RGBA"), overlay).convert("RGB")

    draw_header_bar(
        s6,
        badge="3D CAD PREVIEW  •  100% PARAMETRIC FDM  •  BOTH EDITIONS INCLUDED",
        title="HIGH-RISE INVASION SNIPER MASK",
        subtitle="4-STRAP CLEAN FOREHEAD  +  5-STRAP ANIME CLASSIC  •  NO AMS NEEDED",
    )
    d6 = ImageDraw.Draw(s6)
    f_ed = load_din(34, weight=700, width=88)
    f_ed_sub = load_ui(24, bold=False)
    for cx, label, sub in [
        (680, "4-STRAP EDITION (NO TOP STRAP)", "Smooth clean forehead — ideal for bangs, wigs & hats"),
        (1720, "5-STRAP EDITION (ANIME CLASSIC)", "Includes 12 o'clock top forehead strap + T-loop anchor"),
    ]:
        d6.rounded_rectangle([cx - 430, 1460, cx + 430, 1572], radius=22, fill=(14, 19, 29), outline=C_CYAN, width=3)
        d6.text((cx, 1496), label, fill=C_CYAN_LIGHT, font=f_ed, anchor="mm")
        d6.text((cx, 1540), sub, fill=C_WHITE, font=f_ed_sub, anchor="mm")

    draw_footer_pills(s6, ["ZERO AMS NEEDED", "NO-SEW WIG-SAFE STRAPS", "INNER MESH FRAMES", "PDF BUILD GUIDE INCLUDED"], y_center=1688)
    p6 = PRIMED_DIR / "06_CAD_Hero_BothEditions_4x3_2400x1800.jpg"
    s6.save(p6, quality=94)
    out["slide_06"] = p6

    # -----------------------------------------------------------------------
    # Slide 07: Exploded Multi-Part Anatomy with PIXEL-EXACT Non-Crossing Radial Callouts
    # -----------------------------------------------------------------------
    s7 = make_studio_bg(2400, 1800)
    # Direct 1:1 un-cropped placement shifted +60px down so top silver rivet sits at y=415 (200px clear of header!)
    y_shift = 60
    s7.paste(expl_img, (0, y_shift))
    overlay7 = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    od7 = ImageDraw.Draw(overlay7)
    for y in range(0, 275):
        a = int(245 * (1.0 - y / 275.0) ** 1.3)
        od7.line([(0, y), (2400, y)], fill=(12, 16, 24, a))
    for y in range(1580, 1800):
        a = int(240 * ((y - 1580) / 220.0) ** 1.2)
        od7.line([(0, y), (2400, y)], fill=(10, 13, 20, a))
    s7 = Image.alpha_composite(s7.convert("RGBA"), overlay7).convert("RGB")
    draw_header_bar(
        s7,
        badge="3D CAD PREVIEW  •  COLOR-SEPARATED ZERO-AMS ASSEMBLY",
        title="SNAP-TOGETHER MULTI-COLOR KIT",
        subtitle="NO PAINTING REQUIRED  •  PRINT WHITE, BLACK & SILVER ON SEPARATE PLATES",
    )

    # Pixel-exact targets verified directly against MW225_Exploded_Anatomy_4x3.png (+60px Y shift)!
    line_layer = Image.new("RGBA", (2400, 1800), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    callouts = [
        ((1188, 438 + y_shift), (650, 445),  (320, 445),  "TOP FOREHEAD TAB (5-STRAP)", "Skip on 4-Strap clean-forehead version"),
        ((606,  730 + y_shift), (565, 815),  (300, 815),  "DOMED SILVER RIVET CAPS", "Print flat in 11 min — 0 supports + spares!"),
        ((745, 1175 + y_shift), (610, 1250), (320, 1250), "FLAT INTERCHANGEABLE TABS", "Print dead-flat (0 supports) — drop over pin!"),
        ((1382, 665 + y_shift), (1685, 530), (2015, 530), "INNER EYE & MOUTH FRAMES", "Pull black tulle/pantyhose drum-tight!"),
        ((1520, 910 + y_shift), (1685, 910), (2015, 910), "5-STRAP 3-WAY CROWN BUCKLE", "Clicks locked — top strap built right in!"),
        ((1525, 1195 + y_shift),(1685, 1275),(2015, 1275),"6.6mm CLICK-LOCK BUCKLE", "Long-lever deadbolt + built-in adjusters"),
    ]
    for tgt, elb, boxc, _, _ in callouts:
        ld.line([tgt, elb, boxc], fill=(*C_CYAN, 235), width=5)
        ld.ellipse([tgt[0] - 11, tgt[1] - 11, tgt[0] + 11, tgt[1] + 11], fill=(*C_CYAN, 255), outline=(255, 255, 255, 255), width=3)

    s7 = Image.alpha_composite(s7.convert("RGBA"), line_layer).convert("RGB")
    d7 = ImageDraw.Draw(s7)
    f_ct = load_din(28, weight=700, width=88)
    f_cd = load_ui(21, bold=False)
    for _, _, (bx, by), ctitle, cdesc in callouts:
        bw, bh = 490, 110
        x0, y0, x1, y1 = bx - bw // 2, by - bh // 2, bx + bw // 2, by + bh // 2
        d7.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(13, 18, 28), outline=C_CYAN, width=3)
        d7.text((bx, by - 20), ctitle, fill=C_CYAN_LIGHT, font=f_ct, anchor="mm")
        d7.text((bx, by + 20), cdesc, fill=C_WHITE, font=f_cd, anchor="mm")

    draw_footer_pills(s7, ["100% HAND-CODED CAD", "SMOOTH ROUNDED RIM", "BUILT-IN STRAP LOOPS", "20-MIN ASSEMBLY"], y_center=1688)
    p7 = PRIMED_DIR / "07_CAD_Exploded_Anatomy_Callouts_4x3_2400x1800.jpg"
    s7.save(p7, quality=94)
    out["slide_07"] = p7

    # -----------------------------------------------------------------------
    # Slide 08: Ergonomic Mannequin Fit & Clean Inner Back Architecture
    # -----------------------------------------------------------------------
    s8 = make_studio_bg(2400, 1800)
    draw_header_bar(
        s8,
        badge="3D CAD PREVIEW  •  ERGONOMIC ALL-DAY CONVENTION FIT",
        title="ENGINEERED FOR REAL FACES & WIGS",
        subtitle="BREATHABLE NOSE & EYE CLEARANCE  •  EAR-CLEAR STRAPS  •  HIDDEN CHIN MARK",
    )
    d8 = ImageDraw.Draw(s8)
    card_specs = [
        (95, 260, 1165, 1470, man_img, "SEATED ON ADULT HEAD FORM (4-STRAP)", "Clears nose, cheeks & ears cleanly — straps run above & below ears!"),
        (1235, 260, 2305, 1470, back_img, "CLEAN SMOOTH INTERIOR & BUILT-IN LOOPS", "Strong inner strap loops carry 100% of elastic pull + inner mesh frames"),
    ]
    f_card_t = load_din(32, weight=700, width=88)
    f_card_s = load_ui(23, bold=False)
    for x0, y0, x1, y1, src_im, ctitle, csub in card_specs:
        d8.rounded_rectangle([x0, y0, x1, y1], radius=26, fill=C_CARD, outline=C_BORDER, width=3)
        inner_im = fit_cover(src_im, (x1 - x0) - 24, (y1 - y0) - 140, focus=(0.5, 0.5), zoom=1.0)
        s8.paste(inner_im, (x0 + 12, y0 + 12))
        d8 = ImageDraw.Draw(s8)
        d8.text(((x0 + x1) // 2, y1 - 86), ctitle, fill=C_CYAN_LIGHT, font=f_card_t, anchor="mm")
        d8.text(((x0 + x1) // 2, y1 - 42), csub, fill=C_WHITE, font=f_card_s, anchor="mm")

    # Quick sizing strip at bottom
    d8.rounded_rectangle([95, 1508, 2305, 1618], radius=22, fill=(13, 19, 30), outline=C_CYAN, width=3)
    d8.text((1200, 1545), "QUICK SIZING GUIDE:   100% = Standard Fit   |   93–95% = Smaller Fit   |   105–107% = Larger Fit / Glasses", fill=C_WHITE, font=load_din(32, 700, 86), anchor="mm")
    d8.text((1200, 1588), "Tip: If you resize the mask in Bambu Studio, resize the tabs, rivets & mesh frames by the exact same %!", fill=C_MUTED, font=load_ui(23), anchor="mm")
    draw_footer_pills(s8, ["ZERO NOSE SQUISH", "18.8mm EAR CLEARANCE", "DRUM-TIGHT MESH RINGS", "@COSPLAYDAD3D SHIELD INSIDE"], y_center=1702)
    p8 = PRIMED_DIR / "08_CAD_Mannequin_Fit_And_Clearances_4x3_2400x1800.jpg"
    s8.save(p8, quality=94)
    out["slide_08"] = p8

    # -----------------------------------------------------------------------
    # Slide 09: Bambu Studio 256x256 4-Plate Live-Sliced Layout Card
    # -----------------------------------------------------------------------
    s9 = make_studio_bg(2400, 1800)
    draw_header_bar(
        s9,
        badge="3D CAD PREVIEW  •  CLI-VERIFIED BAMBU STUDIO .3MF PROFILES",
        title="READY-TO-PRINT 256mm COLOR PLATES",
        subtitle="FITS P2S / X1C / P1S / A1 / H2S  •  ZERO AMS REQUIRED  •  0 FRONT SUPPORTS",
    )
    d9 = ImageDraw.Draw(s9)
    # Pull exact live-sliced stats from flagship 4-plate entry (index 2)
    flagship = slice_stats[2]["plates"]
    plate_meta = [
        ("PLATE 1  •  WHITE PLA", "4-Strap Mask (No Top Strap)", f"{flagship[0]['grams']}g  |  {flagship[0]['time']}", C_WHITE),
        ("PLATE 2  •  WHITE PLA", "5-Strap Mask (With Top Strap)", f"{flagship[1]['grams']}g  |  {flagship[1]['time']}", C_WHITE),
        ("PLATE 3  •  MATTE BLACK PLA", "Tabs + Mesh Frames + Buckles", f"{flagship[2]['grams']}g  |  {flagship[2]['time']}", C_CYAN_LIGHT),
        ("PLATE 4  •  SILK SILVER PLA", "6x Domed Rivets (0 Supports!)", f"{flagship[3]['grams']}g  |  {flagship[3]['time']}", C_GOLD),
    ]
    f_pt = load_din(30, 700, 88)
    f_ps = load_ui(23, bold=True)
    f_pm = load_din(32, 700, 88)
    for idx in range(4):
        x0 = 78 + idx * 572
        y0 = 285
        x1 = x0 + 536
        y1 = 1480
        d9.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=C_CARD, outline=C_BORDER, width=3)
        th_im = Image.open(THUMBS_DIR / f"plate_{idx + 1}.png").convert("RGB").resize((492, 492), Image.Resampling.LANCZOS)
        # Wait: make square thumbnail centered nicely with large clean stat block underneath!
        s9.paste(th_im, (x0 + 22, y0 + 135))
        d9 = ImageDraw.Draw(s9)
        pt, ps, pm, col_t = plate_meta[idx]
        d9.text(((x0 + x1) // 2, y0 + 48), pt, fill=col_t, font=f_pt, anchor="mm")
        d9.text(((x0 + x1) // 2, y0 + 94), ps, fill=C_MUTED, font=f_ps, anchor="mm")
        # Big crisp time/weight pill
        draw_pill(d9, (x0 + x1) // 2, y0 + 700, pm, f_pm, fill=(11, 16, 25), text_fill=C_EMERALD, pad_x=26, pad_y=14, outline=C_EMERALD, outline_w=3)
        notes_by_plate = [
            ["• Smooth 0.16 mm porcelain walls", "• 10mm brim + inner tree supports", "• Clean forehead (4 side straps)", "• Uncheck if printing Plate 2!"],
            ["• Smooth 0.16 mm porcelain walls", "• 10mm brim + inner tree supports", "• Classic anime top forehead mount", "• Uncheck if printing Plate 1!"],
            ["• 12 SEPARATE flat objects (0 supp!)", "• 5 interchangeable flat edge tabs", "• 3 flat flexible eye/mouth rings", "• 6.6mm Click-Lock & 3-Way Buckles"],
            ["• 6 SEPARATE flat objects (0 supp!)", "• Prints 100% flat in 11 minutes", "• Includes spare buttons (1.2 g)", "• Or use a silver Sharpie marker!"],
        ]
        f_bn = load_ui(24)
        for j, line in enumerate(notes_by_plate[idx]):
            d9.text((x0 + 36, y0 + 795 + j * 86), line, fill=C_WHITE, font=f_bn)

    tot4_g = round(sum(p["grams"] for p in slice_stats[0]["plates"]))
    tot5_g = round(sum(p["grams"] for p in slice_stats[1]["plates"]))
    draw_footer_pills(s9, [f"~{tot4_g}g TOTAL (4-STRAP)", f"~{tot5_g}g TOTAL (5-STRAP)", "ALL PARTS SEPARATE & FLAT", "VERIFIED IN BAMBU STUDIO"], y_center=1675)
    p9 = PRIMED_DIR / "09_CAD_Bambu_P2S_4Plate_Layout_4x3_2400x1800.jpg"
    s9.save(p9, quality=94)
    out["slide_09"] = p9

    # -----------------------------------------------------------------------
    # Slide 09b: Flagship Compliant Side-Release Mask Buckle Engineering Cutaway!
    # -----------------------------------------------------------------------
    cut_p = CONCEPT_DIR / "MW225_Buckle_Cutaway_Top.png"
    iso_p = CONCEPT_DIR / "MW225_Buckle_3Way_Iso.png"
    if cut_p.exists() and iso_p.exists():
        s9b = make_studio_bg(2400, 1800)
        draw_header_bar(
            s9b,
            badge="3D CAD PREVIEW  •  @COSPLAYDAD3D SIGNATURE MASK HARDWARE v2.0",
            title="6.6mm CLICK-LOCK WIG-SAFE BUCKLES",
            subtitle="LONG-LEVER -6° DEADBOLT  •  EFFORTLESS ~3 N CLICK  •  NO SEWING OR SUPPORTS",
        )
        d9b = ImageDraw.Draw(s9b)
        b_cards = [
            (95, 265, 1165, 1455, Image.open(cut_p).convert("RGB"),
             "INSIDE LOOK — LONG-LEVER -6° DEADBOLT + STOP",
             "3.6mm total deadbolt lock + smooth funnel + calibrated over-bend stops!"),
            (1235, 265, 2305, 1455, Image.open(iso_p).convert("RGB"),
             "5-STRAP 3-WAY CROWN HUB (6.6mm ULTRA-SLIM)",
             "Enclosed smooth shell won't snag wigs + top strap clears both pinch pads!"),
        ]
        for x0, y0, x1, y1, src_im, ctitle, csub in b_cards:
            d9b.rounded_rectangle([x0, y0, x1, y1], radius=26, fill=C_CARD, outline=C_BORDER, width=3)
            box_w, box_h = (x1 - x0) - 24, (y1 - y0) - 140
            # Fit-contain on matching dark studio backdrop so full buckle tails keep generous left/right margin!
            bg_col = src_im.getpixel((4, 4))
            inner_im = Image.new("RGB", (box_w, box_h), bg_col)
            scale = min((box_w - 36) / src_im.width, (box_h - 36) / src_im.height)
            rw, rh = int(src_im.width * scale), int(src_im.height * scale)
            resized = src_im.resize((rw, rh), Image.Resampling.LANCZOS)
            inner_im.paste(resized, ((box_w - rw) // 2, (box_h - rh) // 2))
            s9b.paste(inner_im, (x0 + 12, y0 + 12))
            d9b = ImageDraw.Draw(s9b)
            d9b.text(((x0 + x1) // 2, y1 - 86), ctitle, fill=C_CYAN_LIGHT, font=load_din(31, 700, 88), anchor="mm")
            d9b.text(((x0 + x1) // 2, y1 - 42), csub, fill=C_WHITE, font=load_ui(23), anchor="mm")

        d9b.rounded_rectangle([95, 1495, 2305, 1605], radius=22, fill=(13, 19, 30), outline=C_CYAN, width=3)
        d9b.text((1200, 1532), "BUILT-IN NO-SEW WAVY-GRIP STRAP TAILS:  Just weave 3/4\" (20mm) elastic straight into BOTH halves — zero loose tri-glides!", fill=C_WHITE, font=load_din(30, 700, 86), anchor="mm")
        d9b.text((1200, 1576), "Prints 100% flat on PEI with zero supports (twin floor-to-roof ribs, <=8.9mm throat bridge) — crisp ~2.9 N CLICK & blind-feel pinch pads!", fill=C_MUTED, font=load_ui(22), anchor="mm")
        draw_footer_pills(s9b, ["ZERO FALL-OUT WHEN SLACK", "EFFORTLESS ~2.9 N CLICK", "0 SUPPORTS ON PEI", "BUILT-IN ADJUSTERS"], y_center=1692)
        p9b = PRIMED_DIR / "09b_CAD_SideRelease_Buckle_Cutaway_4x3_2400x1800.jpg"
        s9b.save(p9b, quality=94)
        out["slide_09b"] = p9b

    return out


# ---------------------------------------------------------------------------
# Stage-1 Native 4:5 (1440x1800) Instagram Carousel Slides (`02_`–`06_`)
# ---------------------------------------------------------------------------

def build_instagram_stage1(slice_stats: list[dict]) -> None:
    IG_DIR.mkdir(parents=True, exist_ok=True)
    hero_img = Image.open(CONCEPT_DIR / "MW225_Hero_BothEditions_4x3.png").convert("RGB")
    expl_img = Image.open(CONCEPT_DIR / "MW225_Exploded_Anatomy_4x3.png").convert("RGB")
    man_img = Image.open(CONCEPT_DIR / "MW225_Mannequin_3Q_4Strap_4x3.png").convert("RGB")
    back_img = Image.open(CONCEPT_DIR / "MW225_InnerBack_Details_4x3.png").convert("RGB")

    def make_ig_slide(out_name: str, badge: str, title: str, subtitle: str, body_im: Image.Image, pills: list[str], focus=(0.5, 0.5), zoom=1.0):
        c = make_studio_bg(1440, 1800)
        crop = fit_cover(body_im, 1340, 1180, focus=focus, zoom=zoom)
        d = ImageDraw.Draw(c)
        d.rounded_rectangle([46, 260, 1394, 1456], radius=28, fill=C_CARD, outline=C_BORDER, width=3)
        c.paste(crop, (50, 268))
        draw_header_bar(c, badge, title, subtitle)
        draw_footer_pills(c, pills, y_center=1665)
        c.save(IG_DIR / out_name, quality=94)

    make_ig_slide(
        "02_IG_CAD_BothEditions_4x5_1440x1800.jpg",
        "3D CAD PREVIEW  •  2 VERSIONS INCLUDED",
        "4-STRAP OR 5-STRAP?",
        "CLEAN FOREHEAD EDITION + ANIME CLASSIC IN ONE KIT",
        hero_img,
        ["NO AMS NEEDED", "ZERO PAINTING", "FREE ON MAKERWORLD"],
        focus=(0.5, 0.50), zoom=0.98,
    )
    tot4_ig = round(sum(p["grams"] for p in slice_stats[0]["plates"]))
    make_ig_slide(
        "03_IG_Exploded_ZeroAMS_4x5_1440x1800.jpg",
        "3D CAD PREVIEW  •  SNAP-TOGETHER BUILD",
        "NO PAINT. NO SEWING.",
        "FLAT INTERCHANGEABLE TABS + SILVER RIVETS + MESH RINGS",
        expl_img,
        ["DRUM-TIGHT MESH FRAMES", "6.6mm CLICK-LOCK BUCKLES"],
        focus=(0.52, 0.50), zoom=0.95,
    )
    make_ig_slide(
        "04_IG_Mannequin_Fit_4x5_1440x1800.jpg",
        "3D CAD PREVIEW  •  ALL-DAY CON COMFORT",
        "BUILT FOR REAL FACES",
        "CLEARS NOSE, EYELASHES & EARS  •  NO TUNNEL VISION",
        man_img,
        ["10.9mm NOSE ROOM", "EAR-CLEAR STRAPS", "100% PARAMETRIC"],
        focus=(0.48, 0.50), zoom=1.05,
    )
    make_ig_slide(
        "05_IG_InnerBack_Details_4x5_1440x1800.jpg",
        "3D CAD PREVIEW  •  SMART INTERIOR",
        "CLEAN INSIDE & OUT",
        "BUILT-IN STRAP LOOPS + FLAT FLEXIBLE EYE & SMILE RINGS",
        back_img,
        [f"~{tot4_ig}g PLA TOTAL", "FITS 256mm PRINTERS"],
        focus=(0.5, 0.50), zoom=1.02,
    )

    # Slide 06: CTA Slide
    c6 = make_studio_bg(1440, 1800)
    draw_header_bar(
        c6,
        badge="FREE 3D PRINT FILES + ILLUSTRATED PDF BUILD GUIDE",
        title="PRINT IT THIS WEEKEND",
        subtitle="DOWNLOAD FREE ON MAKERWORLD  •  @COSPLAYDAD3D",
    )
    d6 = ImageDraw.Draw(c6)
    crop6 = fit_cover(hero_img, 1240, 800, focus=(0.5, 0.52), zoom=1.05)
    d6.rounded_rectangle([94, 290, 1346, 1106], radius=28, fill=C_CARD, outline=C_CYAN, width=4)
    c6.paste(crop6, (100, 298))
    d6 = ImageDraw.Draw(c6)
    d6.rounded_rectangle([94, 1150, 1346, 1525], radius=26, fill=(14, 20, 31), outline=C_CYAN, width=3)
    d6.text((720, 1218), "COMMENT \"SMILE\" FOR THE LINK!", fill=C_CYAN_LIGHT, font=load_din(56, 700, 86), anchor="mm")
    d6.text((720, 1300), "OR TAP THE LINK IN BIO -> @COSPLAYDAD3D", fill=C_WHITE, font=load_din(38, 700, 88), anchor="mm")
    d6.text((720, 1378), "Includes BOTH 4-Strap (No Top Strap) & 5-Strap Anime Classic .3MF profiles,", fill=C_MUTED, font=load_ui(27), anchor="mm")
    d6.text((720, 1422), "Zero-Sew Wig-Safe Clasps, Inner Mesh Rings & Step-by-Step PDF Build Guide!", fill=C_MUTED, font=load_ui(27), anchor="mm")
    d6.text((720, 1476), "Tap SAVE / COLLECT on MakerWorld so it's waiting in Bambu Studio on your PC!", fill=C_GOLD, font=load_ui(26, bold=True), anchor="mm")
    draw_footer_pills(c6, ["4-STRAP + 5-STRAP", "NO AMS", "ZERO SEWING"], y_center=1665)
    c6.save(IG_DIR / "06_IG_MakerWorld_Download_CTA_4x5_1440x1800.jpg", quality=94)

    # Instagram Stage-1 Instructions Word Doc
    doc = Document()
    doc.add_heading("@CosplayDad3D — Instagram Post & Ad Kit (STAGE 1 — AWAITING REAL PRINT HERO)", level=1)
    p = doc.add_paragraph()
    r = p.add_run("STATUS: STAGE 1 PRIMED — Hold Slide 01 (`01_IG_Hero_RealPrint_4x5_1440x1800.jpg`) open until physical printed mask photos arrive! Slides 02–06 are ready right now in native 1440x1800 (4:5).")
    r.bold = True
    r.font.color.rgb = RGB_RED
    doc.add_heading("Caption (Copy-Paste Ready — Zero External URLs in Main Caption)", level=2)
    cap = (
        "My daughter wanted a High-Rise Invasion mask for cosplay — specifically with ONLY the 4 side straps "
        "and a super clean forehead (no top strap!). So we designed it from scratch in CAD AND included the "
        "classic 5-strap anime version right alongside it.\n\n"
        "The best part? Zero AMS needed, zero painting, and ZERO sewing:\n"
        f"• Separate White, Matte Black & Silk Silver plates (~{tot4_ig}g PLA total — every Black & Silver piece prints dead-flat with 0 supports!)\n"
        "• Interchangeable flat-print black edge tabs & flat-printed silver rivet buttons\n"
        "• Drum-tight inner eye & smile mesh rings (just lay black tulle or pantyhose behind and press!)\n"
        "• Ultra-slim 6.6mm click-lock side-release mask buckles with built-in no-sew elastic adjusters & a 3-way 5-strap hub\n"
        "• Illustrated step-by-step PDF build guide — zero paint, zero sewing, con-ready in 20 minutes\n\n"
        "Comment SMILE and I'll send you the free MakerWorld download link (or tap the link in bio)!\n\n"
        "#highriseinvasion #snipermask #cosplaymask #3dprintedcosplay #animecosplay #bambulab #cosplaydiy #cosplaydad3d #makerworld"
    )
    assert_clean_text(cap, "Instagram caption")
    doc.add_paragraph(cap)
    doc.add_heading("Comment-to-DM Keyword", level=2)
    doc.add_paragraph("Keyword: SMILE  |  Auto-Reply placeholder: [STAMP LIVE URL AFTER PUBLISH VIA stamp_makerworld_url.py]")
    doc.save(IG_DIR / "00_INSTAGRAM_POST_AND_AD_INSTRUCTIONS.docx")


# ---------------------------------------------------------------------------
# Word Document Helpers (Clean Tables, Shading, Callout Boxes, Word COM -> PDF)
# ---------------------------------------------------------------------------

def set_cell_bg(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_callout_box(doc: Document, title: str, lines: list[str], bg_hex="EDF9FC", border_hex="0B7A8E") -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, bg_hex)
    set_cell_margins(cell, top=110, bottom=110, left=160, right=160)
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="D0E8EE"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="D0E8EE"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="D0E8EE"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    rt = p.add_run(title)
    rt.bold = True
    rt.font.size = Pt(11)
    rt.font.color.rgb = RGB_CYAN if border_hex == "0B7A8E" else RGB_GOLD
    for idx, ln in enumerate(lines):
        pl = cell.add_paragraph()
        pl.paragraph_format.space_before = Pt(1)
        pl.paragraph_format.space_after = Pt(2 if idx < len(lines) - 1 else 0)
        rl = pl.add_run(ln)
        rl.font.size = Pt(10)
        rl.font.color.rgb = RGB_DARK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None) -> None:
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_i, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_i]
        set_cell_bg(cell, "1B222C")
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for r_i, row_vals in enumerate(rows):
        bg = "F7FAFC" if r_i % 2 == 1 else "FFFFFF"
        for c_i, val in enumerate(row_vals):
            cell = tbl.rows[r_i + 1].cells[c_i]
            set_cell_bg(cell, bg)
            set_cell_margins(cell, top=42, bottom=42, left=95, right=95)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.size = Pt(9.5)
            if c_i == 0:
                r.bold = True
            r.font.color.rgb = RGB_DARK
    if col_widths:
        for row in tbl.rows:
            for idx, w in enumerate(col_widths):
                row.cells[idx].width = Inches(w)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def export_docx_to_pdf_word_com(docx_path: Path, pdf_path: Path) -> None:
    """Converts `.docx` cleanly to `.pdf` using Microsoft Word COM (Windows)."""
    ps_script = f"""
$word = New-Object -ComObject Word.Application
$word.Visible = $false
try {{
    $doc = $word.Documents.Open("{str(docx_path)}")
    $doc.SaveAs([ref]"{str(pdf_path)}", [ref]17)
    $doc.Close()
}} finally {{
    $word.Quit()
}}
"""
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True, timeout=90)
    assert res.returncode == 0 and pdf_path.exists(), f"Word COM PDF export failed:\n{res.stdout}\n{res.stderr}"


# ---------------------------------------------------------------------------
# 1. Clean Universal Cosplay Build Guide (`.docx` + `.pdf`, Plain English, 0 Jargon!)
# ---------------------------------------------------------------------------

def build_cosplay_build_guide(slice_stats: list[dict]) -> tuple[Path, Path]:
    GUIDE_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document()

    for sec in doc.sections:
        sec.top_margin = Inches(0.45)
        sec.bottom_margin = Inches(0.45)
        sec.left_margin = Inches(0.60)
        sec.right_margin = Inches(0.60)

    style_norm = doc.styles["Normal"]
    style_norm.font.name = "Segoe UI"
    style_norm.font.size = Pt(9.5)
    style_norm.font.color.rgb = RGB_DARK

    # Clean Modern Header Banner
    hdr_tbl = doc.add_table(rows=1, cols=1)
    hdr_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    hc = hdr_tbl.cell(0, 0)
    set_cell_bg(hc, "121822")
    set_cell_margins(hc, top=140, bottom=140, left=180, right=180)
    hp1 = hc.paragraphs[0]
    hp1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp1.paragraph_format.space_after = Pt(3)
    hr1 = hp1.add_run("HIGH-RISE INVASION SNIPER MASK — BUILD GUIDE")
    hr1.bold = True
    hr1.font.size = Pt(16.5)
    hr1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    hp2 = hc.add_paragraph()
    hp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp2.paragraph_format.space_before = Pt(0)
    hp2.paragraph_format.space_after = Pt(0)
    hr2 = hp2.add_run("4-Strap & 5-Strap Cosplay Kit  •  No Paint, No Sewing, No AMS  •  @CosplayDad3D")
    hr2.bold = True
    hr2.font.size = Pt(10)
    hr2.font.color.rgb = RGBColor(0x67, 0xE8, 0xF9)

    p_intro = doc.add_paragraph()
    p_intro.paragraph_format.space_before = Pt(8)
    p_intro.paragraph_format.space_after = Pt(6)
    p_intro.add_run(
        "Everything prints color-separated in White, Black, and Silver so you can skip sanding, painting, and sewing. "
        "Dry-fit each piece before adding super glue — assembly takes about 20 minutes."
    )

    # Hero side-by-side 4-Strap vs 5-Strap visual (sized cleanly so Page 1 holds intro + checklist + supplies + plates!)
    p_img0 = doc.add_paragraph()
    p_img0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img0.paragraph_format.space_before = Pt(0)
    p_img0.paragraph_format.space_after = Pt(2)
    p_img0.add_run().add_picture(str(STEPS_DIR / "step_03_4strap_vs_5strap.png"), width=Inches(3.25))
    p_cap0 = doc.add_paragraph()
    p_cap0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap0.paragraph_format.space_after = Pt(6)
    rc0 = p_cap0.add_run("Left: 4-Strap Edition (clean forehead, no top strap)   |   Right: 5-Strap Edition (includes top forehead strap)")
    rc0.italic = True
    rc0.font.size = Pt(9)
    rc0.font.color.rgb = RGB_MUTED

    add_callout_box(
        doc,
        "Quick Checklist Before You Start",
        [
            "• Dry-fit first: All black edge tabs are identical and interchangeable — test-drop one over any raised pocket pin before opening the glue.",
            "• Check sizing BEFORE printing: 100% = Standard Fit (most faces with a foam strip inside) | 93%–95% = Smaller Fit | 105%–107% = Larger Fit or room for glasses. Always scale every plate by the same % so all parts match.",
            "• DO NOT GLUE the buckles or straps: The click buckles and elastic adjusters stay completely removable.",
        ],
    )

    h1 = doc.add_heading("Supplies & Print Plates", level=2)
    h1.runs[0].font.color.rgb = RGB_CYAN
    add_styled_table(
        doc,
        ["Supply", "Qty", "What to Grab"],
        [
            ["Super glue gel", "1 tube", "Gel formula stays put and won't run onto the white front face."],
            ["3/4-inch (20 mm) flat black elastic", "~1.5 yards", "Any craft store or Amazon (search: \"3/4 inch flat black elastic\")."],
            ["Thin black see-through fabric", "3 squares", "Black tulle, organza, mesh, or thin black tights — pitch-black look outside, clear view inside."],
            ["Stick-on EVA craft foam (optional)", "1 strip", "2–3 mm foam strip inside the forehead for all-day comfort."],
            ["Scissors", "1 pair", "For cutting elastic straps and trimming extra eye/mouth mesh."],
        ],
        col_widths=[1.95, 0.95, 4.3],
    )

    p_pl_note = doc.add_paragraph()
    p_pl_note.paragraph_format.space_after = Pt(4)
    p_pl_note.add_run("Print Plates (Pre-configured in the .3mf — print Plate 1 OR Plate 2, plus Plates 3 & 4):").bold = True

    f_plates = slice_stats[2]["plates"]
    add_styled_table(
        doc,
        ["Plate", "Color", "Parts Included", "Est. Time & Filament"],
        [
            ["Plate 1 (Option A)", "White PLA", "4-Strap Mask (clean forehead, no top strap)", f"{f_plates[0]['time']}  •  {f_plates[0]['grams']}g"],
            ["Plate 2 (Option B)", "White PLA", "5-Strap Mask (classic anime top strap included)", f"{f_plates[1]['time']}  •  {f_plates[1]['grams']}g"],
            ["Plate 3", "Matte Black PLA", "5 flat interchangeable tabs + 3 flat mesh rings + 2 click-lock buckles (0 supports!)", f"{f_plates[2]['time']}  •  {f_plates[2]['grams']}g"],
            ["Plate 4", "Silk Silver PLA", "6 domed rivet buttons (includes spares — or hit white ones with a silver Sharpie)", f"{f_plates[3]['time']}  •  {f_plates[3]['grams']}g"],
        ],
        col_widths=[1.35, 1.25, 3.05, 1.55],
    )
    # Remove trailing empty spacer paragraph so Word doesn't create a blank page before Step 1!
    if doc.paragraphs and not doc.paragraphs[-1].text.strip():
        p_el = doc.paragraphs[-1]._element
        p_el.getparent().remove(p_el)

    # Step 1 (clean page_break_before -> guaranteed exact 3-page layout with zero blank pages!)
    hs1 = doc.add_heading("Step 1 — Attach the Black Edge Tabs & Silver Rivets", level=2)
    hs1.paragraph_format.page_break_before = True
    hs1.runs[0].font.color.rgb = RGB_CYAN
    p_i1 = doc.add_paragraph()
    p_i1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_i1.paragraph_format.space_after = Pt(4)
    p_i1.add_run().add_picture(str(STEPS_DIR / "step_01_tabs_and_rivets.png"), width=Inches(4.35))

    for bold_lead, body in [
        ("Drop any black tab onto any pocket: ",
         "All black edge tabs are identical and interchangeable — you can't put one on the wrong side! Each flat tab has a round hole underneath that snaps straight over the raised alignment pin inside every white mask pocket. (Building the 4-Strap mask? Skip the 5th spare tab.)"),
        ("Glue the tabs flush: ",
         "Add 2 small dots of super glue gel inside the flat white pocket, press the black tab straight down over the alignment pin, and hold 15 seconds until seated tight."),
        ("Drop in the silver rivets: ",
         "Put 1 tiny dot of glue in the round recess on the front of each black tab, press a silver rivet in curved-side out, and hold 10 seconds."),
    ]:
        pb = doc.add_paragraph(style="List Bullet")
        pb.paragraph_format.space_after = Pt(3)
        pb.add_run(bold_lead).bold = True
        pb.add_run(body)

    # Step 2
    hs2 = doc.add_heading("Step 2 — Lock In the Black Eye & Smile Mesh", level=2)
    hs2.runs[0].font.color.rgb = RGB_CYAN
    p_i2 = doc.add_paragraph()
    p_i2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_i2.paragraph_format.space_after = Pt(4)
    p_i2.add_run().add_picture(str(STEPS_DIR / "step_02_mesh_retainer_frames.png"), width=Inches(4.35))

    for bold_lead, body in [
        ("Cut 3 fabric squares: ",
         "Cut black tulle, organza, mesh, or thin black tights about 1 inch larger than each eye opening and the smile. Check visibility through one single layer first."),
        ("Flex & clamp with the slim black rings: ",
         "Flip the mask face-down, lay a fabric square over an opening, and gently flex the thin matching black ring right into the inside curve of the mask — it hugs the rim and stretches the fabric tight like an embroidery hoop."),
        ("Glue & trim clean: ",
         "Lift one edge of the ring slightly, add 4 small dots of super glue gel (or hot glue) around the outer rim, and press down until set. Trim off any excess fabric outside the ring. Repeat for all 3 openings."),
    ]:
        pb = doc.add_paragraph(style="List Bullet")
        pb.paragraph_format.space_after = Pt(3)
        pb.add_run(bold_lead).bold = True
        pb.add_run(body)

    # Step 3
    hs3 = doc.add_heading("Step 3 — Thread the Straps & Click Buckles (No Sewing)", level=2)
    hs3.paragraph_format.page_break_before = True
    hs3.runs[0].font.color.rgb = RGB_CYAN
    p_i4 = doc.add_paragraph()
    p_i4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_i4.paragraph_format.space_after = Pt(4)
    p_i4.add_run().add_picture(str(STEPS_DIR / "step_04_wigsafe_hardware.png"), width=Inches(4.85))
    p_cap4 = doc.add_paragraph()
    p_cap4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap4.paragraph_format.space_after = Pt(6)
    rc4 = p_cap4.add_run("Left: 2-Way side-release buckle (push together to click locked; pinch the textured side pads to release). Right: 5-Strap 3-Way buckle with the top-strap slots built right in (shown in two colors for clarity — all pieces print in black).")
    rc4.italic = True
    rc4.font.size = Pt(9)
    rc4.font.color.rgb = RGB_MUTED

    for bold_lead, body in [
        ("Test-click the buckles (DO NOT GLUE): ",
         "Push each 3-prong half straight into the smooth funneled socket until it clicks locked, then pinch the textured side pads to release. The slim closed shell lies flat under hair and wigs and won't pop open when slack."),
        ("Loop the 4 side straps: ",
         "Flip the mask over and find the strong white strap loops built right behind each black edge tab (they carry 100% of the strap pull so your front tabs never loosen). Cut 4 strips of 3/4-inch black elastic (~10–11 inches each), loop each through a white mask loop, and weave the tail through the twin wavy slots on the back of your buckle halves. The wavy grip locks the elastic with zero sewing and adjusts in seconds."),
        ("Ear-clear strap routing: ",
         "Clip the upper-left and upper-right straps together across the back of your head ABOVE your ears, and clip the lower straps together BELOW your ears."),
        ("5-Strap Edition ONLY (Top Forehead Strap): ",
         "Use the 3-Way buckle (with the extra top slots) on your upper strap. Cut one ~14-inch strip of black elastic, loop it through the inner forehead loop, run it over the crown of your head, and weave the end into the top wavy slots on the 3-Way buckle."),
    ]:
        pb = doc.add_paragraph(style="List Bullet")
        pb.paragraph_format.space_after = Pt(4)
        pb.add_run(bold_lead).bold = True
        pb.add_run(body)

    # Step 4
    hs4 = doc.add_heading("Step 4 — Comfort Foam & Optional Gloss Finish", level=2)
    hs4.runs[0].font.color.rgb = RGB_CYAN
    for bold_lead, body in [
        ("Forehead padding: ",
         "Stick a ~3-inch strip of soft EVA foam inside the forehead just above the eye rings. It keeps the mask comfortable all day and holds clean breathing space in front of your nose and eyelashes."),
        ("Fine-tuning fit: ",
         "Want a tighter side-to-side fit? Add two small foam pads inside the cheeks beside the smile ring."),
        ("Optional porcelain gloss: ",
         "For a glossy anime finish, mist 2 light coats of clear gloss spray lacquer onto the white mask BEFORE gluing in the black eye/mouth mesh."),
    ]:
        pb = doc.add_paragraph(style="List Bullet")
        pb.paragraph_format.space_after = Pt(3)
        pb.add_run(bold_lead).bold = True
        pb.add_run(body)

    add_callout_box(
        doc,
        "Questions or Build Photos?",
        [
            "Need fit tips or have a question on any step? Drop by https://cosplaydad3d.web.app (@CosplayDad3D Builder Support).",
            "Finished your cosplay? Tag @CosplayDad3D or upload a Make on MakerWorld!",
        ],
        bg_hex="F2FBF6",
        border_hex="0E7A46",
    )

    # MANDATORY JARGON & IP SCAN ON FULL GENERATED DOCUMENT TEXT!
    full_text = "\n".join(p.text for p in doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                full_text += "\n" + c.text
    assert_clean_text(full_text, "Cosplay Build Guide", check_jargon=True)
    assert "teen" not in full_text.lower(), "Avoid calling out 'teen' in universal cosplay guide!"
    print("  [CLEAN COPY CHECK PASSED] Build Guide has 0 banned jargon, 0 IP tokens & universal cosplay voice!")

    # Remove old *_Beginner_Build_Guide* filenames if present
    for old_p in (
        GUIDE_DIR / "MW225_HighRise_Mask_Beginner_Build_Guide.docx",
        GUIDE_DIR / "MW225_HighRise_Mask_Beginner_Build_Guide.pdf",
        PRIMED_DIR / "10_DOC_HighRise_Mask_Beginner_Build_Guide.pdf",
    ):
        if old_p.exists():
            old_p.unlink()

    docx_out = GUIDE_DIR / "MW225_HighRise_Mask_Build_Guide.docx"
    pdf_out = GUIDE_DIR / "MW225_HighRise_Mask_Build_Guide.pdf"
    doc.save(docx_out)
    export_docx_to_pdf_word_com(docx_out, pdf_out)
    primed_pdf = PRIMED_DIR / "10_DOC_HighRise_Mask_Build_Guide.pdf"
    shutil.copy2(pdf_out, primed_pdf)
    print(f"  [GUIDE EXPORTED] {docx_out.name} + {pdf_out.name} -> {primed_pdf.name}")
    return docx_out, pdf_out


# ---------------------------------------------------------------------------
# 2. `MakerWorld_Primed/00_MAKERWORLD_UPLOAD_ANSWERS.docx` + Checklist
# ---------------------------------------------------------------------------

def build_makerworld_upload_answers(slice_stats: list[dict]) -> Path:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)
    doc.styles["Normal"].font.name = "Segoe UI"
    doc.styles["Normal"].font.size = Pt(10)

    h0 = doc.add_heading("MW_225 — High-Rise Invasion Sniper Mask (MakerWorld Upload Answers)", level=1)
    h0.runs[0].font.color.rgb = RGB_DARK

    add_callout_box(
        doc,
        "STAGE 1: MAKERWORLD_PRIMED — AWAITING REAL PRINT PHOTOS FOR SLOTS 01–05",
        [
            "All STLs, CLI-verified Bambu Studio .3mf profiles, 2400x1800 CAD Story Slides (06–09b), and the Illustrated PDF Build Guide (10_DOC) are 100% finished and ready!",
            "Once you print the mask and snap 3+ real camera photos (including 1 on the Bambu PEI build plate), drop them in 01_Inbox_Drop/ and say 'promote MW_225' or 'makerworld_ready for MW_225' to generate Covers 01–02 and clean Real-Life Photos 03–05.",
            "EXCLUSIVE MODEL PROGRAM ELIGIBLE: 100% hand-coded programmatic CAD (ZERO Tripo / ZERO AI mesh) -> Turn Join Exclusive Model Program ON and AI-Generated (AIGC) = No!",
        ],
        bg_hex="FFF8EB",
        border_hex="9A6210",
    )

    # Section 1: Raw Model Files
    doc.add_heading("Section 1 — Top Upload & Raw Model Files", level=2)
    add_styled_table(
        doc,
        ["Form Field", "Exact Setting / Value"],
        [
            ["Model Type", "Original"],
            ["Raw Model Files (Drag from 05_Final_STL_Under500k/)",
             "01A_HighRise_Mask_4Strap_NoTop_mm.stl (4-Strap Clean Forehead Mask)\n"
             "01B_HighRise_Mask_5Strap_Canonical_mm.stl (5-Strap Anime Classic Mask)\n"
             "02_Anime_Strap_Tab_Flat_x4or5_mm.stl (Dead-Flat Interchangeable Tab — print 4x or 5x)\n"
             "03_Silver_Rivet_Button_Flat_x4to6_mm.stl (Flat-Print Domed Rivet — print 4x to 6x)\n"
             "04A_Inner_Mesh_Eye_Ring_Flat_x2_mm.stl (Flat Flexible Eye Mesh Ring — print 2x)\n"
             "04B_Inner_Mesh_Mouth_Ring_Flat_x1_mm.stl (Flat Flexible Mouth Mesh Ring — print 1x)\n"
             "05A_Buckle_Male_ClickPlug_x2_mm.stl (Side-Release Buckle Male Plug — print 2x)\n"
             "05B_Buckle_Female_2Way_Socket_x1or2_mm.stl (2-Way Buckle Socket — print 2x for 4-Strap, 1x for 5-Strap)\n"
             "05C_Buckle_Female_3Way_CrownHub_5StrapOnly_mm.stl (3-Way Upper Crown Hub — 5-Strap Only)"],
            ["Does this model include a Laser & Cut model?", "No"],
        ],
        col_widths=[2.3, 4.9],
    )

    # Section 2: File-by-File Upload Map
    doc.add_heading("Section 2 — File-by-File Upload Map (Inside MakerWorld_Primed/)", level=2)
    add_styled_table(
        doc,
        ["MakerWorld Upload Slot", "File to Upload", "Status"],
        [
            ["* Web/App cover 4:3", "01_Cover_Web_4x3_2400x1800.jpg", "PENDING REAL PRINT PHOTO"],
            ["App cover 3:4", "02_Cover_App_3x4_1800x2400.jpg", "PENDING REAL PRINT PHOTO"],
            ["* Real life photos (3+ clean camera shots!)", "03_RealLife_1..05_RealLife_3 (ZERO text/lines/overlays!)", "PENDING REAL PRINT PHOTOS"],
            ["Model Pictures (Swipe Carousel #1–#5)", "06_CAD_Hero_BothEditions_4x3_2400x1800.jpg\n07_CAD_Exploded_Anatomy_Callouts_4x3_2400x1800.jpg\n08_CAD_Mannequin_Fit_And_Clearances_4x3_2400x1800.jpg\n09_CAD_Bambu_P2S_4Plate_Layout_4x3_2400x1800.jpg\n09b_CAD_SideRelease_Buckle_Cutaway_4x3_2400x1800.jpg", "READY NOW!"],
            ["Documentation -> Assembly Guide", "10_DOC_HighRise_Mask_Build_Guide.pdf", "READY NOW!"],
            ["Step 3 -> Print Profile (.3mf)", "MW225_HighRise_Mask_Complete_BothEditions_P2S_4Plate.3mf\n(or separate 4-Strap & 5-Strap 3-Plate .3mf profiles!)", "CLI VERIFIED & READY!"],
        ],
        col_widths=[2.2, 3.5, 1.5],
    )

    # Section 3: Model Info, SEO Titles (<=50 chars!), Tags & License
    titles = [
        "High-Rise Invasion Sniper Mask (4 & 5 Strap Kit)",
        "High-Rise Invasion Anime Smiley Mask - No AMS",
        "Sniper Smile Mask - 4-Strap & 5-Strap Cosplay",
    ]
    for t in titles:
        assert len(t) <= 50, f"Title too long ({len(t)}): {t}"
        assert_clean_text(t, "MakerWorld Title")

    tags = [
        "high rise invasion", "sniper mask", "tenkuu shinpan", "anime mask", "smiley mask",
        "cosplay mask", "wearable mask", "cosplay prop", "anime cosplay", "halloween mask",
        "no ams", "no sew", "wig safe", "bambu lab", "parametric cad",
        "easy print", "cosplaydad3d", "4 strap", "5 strap", "face mask",
    ]
    tags_str = ", ".join(tags)
    assert_clean_text(tags_str, "MakerWorld Tags")

    doc.add_heading("Section 3 — Model Info, IP-Safe Tags & Exclusive Program", level=2)
    add_styled_table(
        doc,
        ["Form Field", "Exact Copy-Paste Value"],
        [
            ["* Model Name (0/50 HARD LIMIT!)", "\n".join(f"Option {i+1} [{len(t)}/50 chars]: {t}" for i, t in enumerate(titles))],
            ["* Category", "Hobby & DIY > Cosplay  (or Costumes & Accessories > Masks)"],
            ["Tags (20 IP-Safe High-Traffic Tags)", tags_str],
            ["* License -> Standard Digital File License",
             "Allow adaptations? -> No\nAllow commercial uses? -> No\nAllow sharing/redistributing? -> No\nSupported only via Bambu Handy? -> No"],
            ["* Visibility", "Public"],
            ["Join Exclusive Model Program", "ON / CHECKED! (100% hand-coded programmatic CAD — ZERO Tripo / ZERO AI mesh!)"],
            ["AI-Generated (AIGC)", "No"],
        ],
        col_widths=[2.3, 4.9],
    )

    # Section 4: Rich-Text Copy-Paste Description (Also Jargon-Free & IP-Safe!)
    doc.add_heading("Section 4 — Copy-Paste Rich-Text Description & Boost Me Copy", level=2)
    doc.add_paragraph("--- START COPY ---").runs[0].bold = True

    p_d1 = doc.add_paragraph()
    p_d1.add_run("ILLUSTRATED PDF BUILD GUIDE INCLUDED  •  BOTH 4-STRAP & 5-STRAP VERSIONS  •  ZERO AMS & ZERO SEWING!").bold = True

    doc.add_paragraph(
        "Meet the cleanest, easiest-to-build High-Rise Invasion (Tenkuu Shinpan) Sniper Smile Mask for cosplay! "
        "Designed completely from scratch in smooth parametric CAD — zero lumps, zero painting needed, and engineered "
        "to feel awesome on real faces all day at conventions."
    )
    doc.add_heading("Two Mask Versions Included in One Download!", level=3)
    for b_lead, b_txt in [
        ("4-Strap Clean Forehead Edition (Custom Request): ",
         "Uses the 2 upper cheek straps + 2 lower jaw straps only — leaving a sleek, completely uninterrupted white forehead that plays great with bangs, hats, and styled wigs!"),
        ("5-Strap Classic Anime Edition: ",
         "Includes the iconic 12 o'clock top forehead strap tab, silver button, and an included 3-Way Crown Buckle so the top elastic locks cleanly into the upper band with zero sewing!"),
    ]:
        pb = doc.add_paragraph(style="List Bullet")
        pb.add_run(b_lead).bold = True
        pb.add_run(b_txt)

    doc.add_heading("Why Cosplayers Love This Kit", level=3)
    for b_lead, b_txt in [
        ("No AMS, No Painting & Zero Support Headaches on Hardware: ", "Separate White (Mask), Matte Black (5 Flat Interchangeable Edge Tabs + 3 Flat Flexible Mesh Rings + 6.6 mm Click-Lock Buckles — 12 separate clickable flat objects, 0 supports!), and Silk Silver (6 Flat Domed Rivets) plates!"),
        ("Real Built-In Strap Loops: ", "Hidden strong loops built right inside the mask rim carry 100% of elastic tension so the decorative black front tabs never pull loose!"),
        ("Drum-Tight Pitch-Black Eyes & Smile: ", "Includes 3 thin 1.4 mm flat-printing flexible inner mesh rings! Lay a scrap of black tulle, organza, or thin black tights over the inside and flex the black rings into the curve for instant pitch-black anime eyes you can still see and breathe through."),
        ("6.6 mm Click-Lock Side-Release Buckles (Zero Sewing & Zero Fall-Out!): ", "Includes our signature v2.0 low-profile long-lever side-release buckles with an easy one-handed click, positive mechanical locks, built-in over-bend stops, enclosed wig-safe shells, and built-in wavy-grip no-sew adjusters for standard 3/4-inch (20 mm) black elastic (plus a unified 3-way crown hub for the 5-strap version!)."),
        ("Illustrated Step-by-Step PDF Guide: ", "Clear visual assembly guide included right in the Documentation tab — zero guesswork, zero jargon!"),
    ]:
        pb = doc.add_paragraph(style="List Bullet")
        pb.add_run(b_lead).bold = True
        pb.add_run(b_txt)

    doc.add_heading("Quick Sizing & Print Plate Overview (Fits 256x256 mm Printers!)", level=3)
    f_pl = slice_stats[2]["plates"]
    add_styled_table(
        doc,
        ["Plate", "Color", "Parts", "Print Time & Filament"],
        [
            ["Plate 1", "White PLA", "4-Strap Mask (Clean Forehead — No Top Strap)", f"{f_pl[0]['time']} | {f_pl[0]['grams']}g"],
            ["Plate 2", "White PLA", "5-Strap Mask (Anime Classic + Top Strap)", f"{f_pl[1]['time']} | {f_pl[1]['grams']}g"],
            ["Plate 3", "Matte Black PLA", "5 Flat Edge Tabs + 3 Flat Mesh Rings + Click-Lock Buckles (12 Separate Parts, 0 Supports!)", f"{f_pl[2]['time']} | {f_pl[2]['grams']}g"],
            ["Plate 4", "Silk Silver PLA", "6x Flat-Print Domed Rivet Buttons (with spares!)", f"{f_pl[3]['time']} | {f_pl[3]['grams']}g"],
        ],
        col_widths=[0.9, 1.3, 3.2, 1.8],
    )
    doc.add_paragraph(
        "Sizing Guide: 100% fits most cosplayers comfortably with a strip of soft EVA foam inside the forehead. "
        "Scale all plates to 93%–95% for a smaller fit, or 105%–107% for a larger fit / glasses clearance."
    )
    doc.add_paragraph(
        "Fan art inspired by High-Rise Invasion (Tenkuu Shinpan) — created for personal non-commercial cosplay. "
        "Need build help? Visit https://cosplaydad3d.web.app (@CosplayDad3D Builder Support)!"
    )
    doc.add_paragraph("--- END COPY ---").runs[0].bold = True

    doc.add_heading("Boost Me Popup Copy", level=2)
    add_styled_table(
        doc,
        ["Box", "Copy-Paste Text"],
        [
            ["Boost Title (<=60 chars)", "Saved You Hours of Sanding & Sewing? Toss a Boost!"],
            ["Boost Message (<=500 chars)", "Built this mask for my daughter's cosplay and shared both the 4-strap & 5-strap editions for free! If it leveled up your con outfit, a Boost helps fund more free zero-AMS cosplay kits. Post a photo of your Make — I love seeing everyone's builds!"],
        ],
        col_widths=[2.0, 5.2],
    )

    # Section 5: Step 3 Print Profiles
    doc.add_heading("Section 5 — Step 3 (Add Print Profile) Exact .3mf Details", level=2)
    p_rows = []
    for st in slice_stats:
        tot_g = round(sum(p["grams"] for p in st["plates"]), 1)
        p_sum = "\n".join(f"P{p['plate']}: {p['grams']}g ({p['time']})" for p in st["plates"])
        p_rows.append([st["file"], f"{len(st['plates'])} plates | {tot_g}g total", p_sum])
    add_styled_table(
        doc,
        ["Verified .3mf File (Copied in MakerWorld_Primed/)", "Summary", "Per-Plate Real Bambu Slice Stats"],
        p_rows,
        col_widths=[2.7, 1.6, 2.9],
    )

    # Scan upload answers doc for banned IP terms
    all_up = "\n".join(p.text for p in doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                all_up += "\n" + c.text
    assert_clean_text(all_up, "MakerWorld Upload Answers")

    out_docx = PRIMED_DIR / "00_MAKERWORLD_UPLOAD_ANSWERS.docx"
    doc.save(out_docx)

    # Write `00_PRINT_AND_PHOTO_CHECKLIST.md`
    checklist_md = f"""# MW_225 — High-Rise Invasion Sniper Mask: Real Print & Photo Checklist

**Status:** `STAGE 1 — MAKERWORLD_PRIMED` (100% ready for 60-second upload promotion once real physical print photos arrive!)

## 1. Quickest Print Path (Daughter's 4-Strap Custom First!)
- Open **`MakerWorld_Primed/MW225_HighRise_Mask_4Strap_NoTop_P2S_3Plate.3mf`** in Bambu Studio:
  - **Plate 1 (White PLA):** 4-Strap Clean Forehead Mask — `{slice_stats[0]['plates'][0]['grams']}g` | `{slice_stats[0]['plates'][0]['time']}`
  - **Plate 2 (Matte Black PLA):** 4 Edge Tabs + 3 Inner Mesh Frames + Flat Wig-Safe Clasps — `{slice_stats[0]['plates'][1]['grams']}g` | `{slice_stats[0]['plates'][1]['time']}`
  - **Plate 3 (Silk Silver PLA):** 6 Domed Rivet Buttons — `{slice_stats[0]['plates'][2]['grams']}g` | `{slice_stats[0]['plates'][2]['time']}`
- *(Optional: print `MW225_HighRise_Mask_5Strap_Canonical_P2S_3Plate.3mf` Plate 1 to photograph both 4-Strap & 5-Strap side by side!)*

## 2. Real Photos Needed to Promote `MakerWorld_Primed/` -> `MakerWorld_Ready/`
Drop these 4 un-edited camera shots into `01_Inbox_Drop/` and say **"promote MW_225"** or **"makerworld_ready for MW_225"**:
1. **Hero Front / 3/4 Shot** — Assembled white mask with matte black tabs, silver rivets & black eye/mouth mesh on a dark velvet/table backdrop (`4:3` or wide frame -> becomes `01_Cover_Web`, `02_Cover_App`, `03_RealLife_1`, `01_IG_Hero`, `01_FB_Hero`).
2. **Fresh on Bambu Textured PEI Build Plate** — Mask sitting upright on the PEI bed right after printing (`05_RealLife_3` + Step 3 `.3mf` Print Profile Cover + `02_FB_Bambu_PEI_BuildPlate`).
3. **Inside / Hardware Detail Shot** — Showing the clean interior strap loops, drum-tight black mesh rings, and `@cosplaydad3d` chin shield (`04_RealLife_2` + `03_FB_Detail`).
4. **Optional Worn or Side-Angle Shot** — Mask held up or worn (or seated on mannequin) showing clean ear clearance and elastic strap routing!
"""
    (PRIMED_DIR / "00_PRINT_AND_PHOTO_CHECKLIST.md").write_text(checklist_md, encoding="utf-8")

    # Copy all 3 CLI-verified .3mf files right into MakerWorld_Primed/ for zero-hunting upload!
    for tmf in sorted(BMF_DIR.glob("MW225_*.3mf")):
        shutil.copy2(tmf, PRIMED_DIR / tmf.name)

    print(f"  [PRIMED DOCS SAVED] {out_docx}")
    return out_docx


# ---------------------------------------------------------------------------
# 3. Technical `MODEL_LISTING.md` (Engineering specs stay HERE — never in Teen Guide!)
# ---------------------------------------------------------------------------

def write_model_listing(qa: dict, slice_stats: list[dict]) -> Path:
    fit4 = qa["mannequin_fit_4Strap"]
    fit5 = qa["mannequin_fit_5Strap"]
    stl_lines = "\n".join(
        f"| `{s['file']}` | `{s['faces']:,}` | `{s['open_edges']}/{s['nonmanifold_edges']}/{s['degenerate_tris']}` | `{s['islands']}` | `{s['genus']}` | `{s['extents_mm']}` | `{s['size_kb']} KB` |"
        for s in qa["stls"]
    )
    tmf_lines = "\n".join(
        f"- **`{st['file']}`** (`{st['size_kb']} KB`): " + " | ".join(f"P{p['plate']}: {p['grams']}g ({p['time']})" for p in st["plates"])
        for st in slice_stats
    )
    md = f"""# `MW_225` — High-Rise Invasion Sniper Mask (4-Strap & 5-Strap Programmatic CAD Kit)

- **Creator:** `@CosplayDad3D` (Kevin McKinney)
- **Status:** **`STAGE 1 — MAKERWORLD_PRIMED`** (100% Hand-Coded Programmatic CAD + CLI-Verified `.3mf` + Illustrated Build Guide PDF — Awaiting Real Print Photos for Slots `01`–`05`)
- **MakerWorld Exclusive Program:** **ELIGIBLE (`ON`)** — `0%` Tripo / `0%` AI-generated mesh (`AIGC = No`).
- **Maker's Mark:** Full Primary Armorer's Shield (`COSPLAY / DAD 3D`, `22.0 × 19.8 mm`, `0.72 mm` `45°` V-groove deboss) conformed cleanly onto hidden inner center chin (`Z = -18.5 mm`, `3.58 mm` solid wall behind, zero front bleed).

## Two Complete Editions
1. **4-Strap Custom Edition (`01A_HighRise_Mask_4Strap_NoTop_mm.stl`)** — 4 side strap mounts (`UL`, `UR`, `LL`, `LR`) with a 100% smooth, uninterrupted white forehead (zero top strap/pocket/bridge).
2. **5-Strap Canonical Anime Edition (`01B_HighRise_Mask_5Strap_Canonical_mm.stl`)** — Adds the canonical 12 o'clock top forehead planar pocket + raised alignment pin + internal Footman strap bridge + unified 3-Way Crown Buckle Hub (`05C`).

## Quantitative Mannequin Fit Audit (`Adult_Cosplay_Head_Mannequin_mm.stl`)
- **Collision Volume:** `{fit4['mannequin_collision_vol_mm3']} mm³` (Both editions!)
- **Global Min Face Clearance:** `{fit4['global_min_face_clearance_mm']} mm`
- **Ear Front Clearance:** `{fit4['ear_front_clearance_y_mm']} mm` (upper straps clear above ears; lower straps route beneath earlobes)
- **Nose Tip Clearance:** `{fit4['landmark_clearances_mm']['Nose_Tip']} mm`
- **Pupils & Mouth:** `OPEN_WINDOW` (direct sightline & unobstructed breathing)
- **Cheekbones / Temples:** `{fit4['landmark_clearances_mm']['Left_Cheekbone']} mm` / `{fit4['landmark_clearances_mm']['Left_Temple']} mm` symmetric
- **Upper Forehead:** `{fit4['landmark_clearances_mm']['Upper_Forehead']} mm` (4-Strap) / `{fit5['landmark_clearances_mm']['Upper_Forehead']} mm` behind top bridge (5-Strap)
- **Topological Genus Lock:** `Base = 3` (2 eyes + 1 mouth) -> `4-Strap = 7 (+4 bridges)` -> `5-Strap = 8 (+5 bridges)` (0 exterior wall pokes!)

## Watertight 2-Manifold STL Audit (`05_Final_STL_Under500k/`)
| File | Faces | Open/NonMan/Degen | Islands | Genus | Extents (mm) | Size |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
{stl_lines}

## Live-Sliced Bambu Studio `.3mf` Print Profiles (`06_Bambu_3MF_Profile/` & `MakerWorld_Primed/`)
{tmf_lines}

## Generator & Asset Scripts (`c:\\P\\CosplayDad3D\\scripts\\`)
- CAD Engine: `scripts/build_mw225_high_rise_mask.py`
- Bambu `.3mf` Builder & CLI Slicer: `scripts/build_mw225_bambu_3mfs.py`
- Blender 5.2 CUDA Cycles Renderer: `scripts/render_mw225_studio_suite.py`
- Guide & `MakerWorld_Primed` Packager: `scripts/build_mw225_guide_and_primed.py`
"""
    out_md = PROJ_DIR / "MODEL_LISTING.md"
    out_md.write_text(md, encoding="utf-8")
    print(f"  [MODEL LISTING SAVED] {out_md}")
    return out_md


def main() -> None:
    qa = json.loads((WORK_DIR / "mw225_qa_report.json").read_text(encoding="utf-8"))
    slice_stats = json.loads((WORK_DIR / "mw225_slice_stats.json").read_text(encoding="utf-8"))

    print("==========================================================================")
    print("  Building MW_225 Build Guide, MakerWorld_Primed & IG/FB Stage-1 Kits")
    print("==========================================================================")
    build_primed_gallery_slides(slice_stats)
    build_instagram_stage1(slice_stats)
    build_cosplay_build_guide(slice_stats)
    build_makerworld_upload_answers(slice_stats)
    write_model_listing(qa, slice_stats)

    # Run official Facebook_And_Community_Ready Stage-1 generator (zero fake CAD images!)
    fb_script = SCRIPT_DIR / "build_facebook_community_ready.py"
    if fb_script.exists():
        res = subprocess.run(
            [sys.executable, str(fb_script), "MW_225", "--archetype", "cosplay_led"],
            capture_output=True, text=True, timeout=90,
        )
        print("  [FACEBOOK STAGE-1]", res.stdout.strip() or res.stderr.strip())

    print("\nALL MW_225 PRIMED DELIVERABLES COMPLETE!")


if __name__ == "__main__":
    main()
