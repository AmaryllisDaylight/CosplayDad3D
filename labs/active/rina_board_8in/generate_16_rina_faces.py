"""
Rina-chan Board — 16 Iconic Character Expressions Pack Generator
================================================================
Generates 16 faithful, adorable Rina Tennoji (Rina-chan Board) expressions in 3 formats:
  1. 16-page 300 DPI exact 1:1 millimeter US Letter Printable Cardstock PDF
     (`Rina_16_Faces_Printable_USLetter_100pct.pdf`) + individual 300 DPI PNGs
  2. Editable Microsoft Word `.docx` (`Rina_16_Faces_Editable_Templates.docx`)
     with every face sized at exact 1:1 physical scale (6.02" x 5.16") + ruler check!
  3. 16x crisp 1024x768 PNGs for Edition 1 (8-inch LCD Raspberry Pi Zero 2 W)
  4. High-res 4x4 preview contact sheet (`Rina_16_Faces_Showcase_Grid.jpg`) for gallery & Build Guide!
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, List, Tuple

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PI_FACES_DIR = ROOT / "pi_software" / "faces"
PRINT_DIR = ROOT / "lowtech_templates" / "printable_sheets_16"
PI_FACES_DIR.mkdir(parents=True, exist_ok=True)
PRINT_DIR.mkdir(parents=True, exist_ok=True)

# 300 DPI Print Sheet Geometry (exact 1:1 millimeter!)
DPI = 300
PX_PER_MM = DPI / 25.4  # 11.8110236 px/mm
PAGE_W, PAGE_H = int(round(8.5 * DPI)), int(round(11.0 * DPI))  # 2550 x 3300 px

# Exact 1:1 Paper Sheet Cut Outline (153.0 mm W x 131.0 mm H -> drops straight into E2 Rear Carrier!)
SHEET_OUTLINE_MM = [
    (0.0, 44.5), (38.0, 65.5), (76.5, 43.5), (70.0, -44.0), (49.5, -65.5),
    (-49.5, -65.5), (-70.0, -44.0), (-76.5, 43.5), (-38.0, 65.5),
]
SHEET_W_MM = 153.0
SHEET_H_MM = 131.0

# 1024x768 8-inch LCD Geometry (162.05 x 121.54 mm -> 6.319 px/mm)
LCD_W, LCD_H = 1024, 768
LCD_PX_PER_MM = LCD_W / 162.05

WHITE = (255, 255, 255)
INK = (24, 26, 34)
PINK = (242, 72, 152)
PINK_SOFT = (255, 148, 200)
CYAN = (46, 184, 252)
YELLOW = (255, 204, 34)
RED_HEART = (244, 58, 126)
GREY_GUIDE = (160, 168, 180)
FAINT_GUIDE = (212, 218, 228)


class mmCanvas:
    """Resolution-independent millimeter drawing helper so paper (300 DPI) & LCD (1024x768) look identical!"""

    def __init__(self, img: Image.Image, cx: float, cy: float, px_per_mm: float):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.cx = cx
        self.cy = cy
        self.s = px_per_mm

    def pt(self, x_mm: float, y_mm: float) -> Tuple[float, float]:
        return (self.cx + x_mm * self.s, self.cy - y_mm * self.s)

    def rect_mm(self, x_mm: float, y_mm: float, w_mm: float, h_mm: float, fill=None, outline=None, width_mm=0.0, r_mm=0.0):
        x0, y0 = self.pt(x_mm - w_mm / 2.0, y_mm + h_mm / 2.0)
        x1, y1 = self.pt(x_mm + w_mm / 2.0, y_mm - h_mm / 2.0)
        w_px = max(1, int(round(width_mm * self.s))) if width_mm > 0 else 0
        if r_mm > 0:
            self.d.rounded_rectangle([x0, y0, x1, y1], radius=max(1, int(round(r_mm * self.s))), fill=fill, outline=outline, width=w_px)
        else:
            self.d.rectangle([x0, y0, x1, y1], fill=fill, outline=outline, width=w_px)

    def oval_mm(self, x_mm: float, y_mm: float, w_mm: float, h_mm: float, fill=None, outline=None, width_mm=0.0):
        x0, y0 = self.pt(x_mm - w_mm / 2.0, y_mm + h_mm / 2.0)
        x1, y1 = self.pt(x_mm + w_mm / 2.0, y_mm - h_mm / 2.0)
        w_px = max(1, int(round(width_mm * self.s))) if width_mm > 0 else 0
        self.d.ellipse([x0, y0, x1, y1], fill=fill, outline=outline, width=w_px)

    def arc_mm(self, x_mm: float, y_mm: float, w_mm: float, h_mm: float, start: float, end: float, fill, width_mm: float):
        x0, y0 = self.pt(x_mm - w_mm / 2.0, y_mm + h_mm / 2.0)
        x1, y1 = self.pt(x_mm + w_mm / 2.0, y_mm - h_mm / 2.0)
        self.d.arc([x0, y0, x1, y1], start=start, end=end, fill=fill, width=max(2, int(round(width_mm * self.s))))

    def pie_mm(self, x_mm: float, y_mm: float, w_mm: float, h_mm: float, start: float, end: float, fill):
        x0, y0 = self.pt(x_mm - w_mm / 2.0, y_mm + h_mm / 2.0)
        x1, y1 = self.pt(x_mm + w_mm / 2.0, y_mm - h_mm / 2.0)
        self.d.pieslice([x0, y0, x1, y1], start=start, end=end, fill=fill)

    def poly_mm(self, pts_mm: List[Tuple[float, float]], fill=None, outline=None):
        self.d.polygon([self.pt(x, y) for x, y in pts_mm], fill=fill, outline=outline)

    def line_mm(self, pts_mm: List[Tuple[float, float]], fill, width_mm: float):
        self.d.line([self.pt(x, y) for x, y in pts_mm], fill=fill, width=max(2, int(round(width_mm * self.s))), joint="curve")

    def pix(self, gx: float, gy: float, cell_mm: float, color, ox_mm=0.0, oy_mm=0.0):
        self.rect_mm(ox_mm + gx * cell_mm, oy_mm - gy * cell_mm, cell_mm * 0.88, cell_mm * 0.88, fill=color)


# Shared helper motifs (all centered cleanly inside adult IPD +-30.5 mm and inner aperture!)
def _blush(c: mmCanvas, color=PINK, y_mm=-11.5, double=False):
    for side in (-1, 1):
        for dx in (-1, 0, 1):
            c.pix(dx, 0, 4.4, color, ox_mm=side * 45.0, oy_mm=y_mm)
            if double:
                c.pix(dx, 1, 4.4, PINK_SOFT, ox_mm=side * 45.0, oy_mm=y_mm)


def _w_mouth(c: mmCanvas, color=PINK, y_mm=-18.5):
    w_pts = [(-6, 0), (-5, 1), (-4, 2), (-3, 3), (-2, 2), (-1, 1), (0, 0), (1, 1), (2, 2), (3, 3), (4, 2), (5, 1), (6, 0)]
    for gx, gy in w_pts:
        c.pix(gx, gy, 4.2, color, ox_mm=0.0, oy_mm=y_mm)


def _eye_bar(c: mmCanvas, side: int):
    # Centered at X=+-30.5 mm, width 13 mm, height 26 mm (matches adult IPD cut-out eye slots!)
    c.rect_mm(side * 30.5, 11.0, 13.0, 26.0, fill=INK, r_mm=2.2)


def _sweatdrop(c: mmCanvas, x_mm=51.0, y_mm=28.0):
    c.poly_mm([(x_mm, y_mm + 9.0), (x_mm + 5.2, y_mm - 2.0), (x_mm - 5.2, y_mm - 2.0)], fill=CYAN)
    c.oval_mm(x_mm, y_mm - 3.5, 10.4, 10.4, fill=CYAN)


# ---------------------------------------------------------------------------
# 16 Iconic Rina Tennoji (Rina-chan Board) Expressions
# ---------------------------------------------------------------------------

def f01_classic_smile(c: mmCanvas):
    _eye_bar(c, -1); _eye_bar(c, 1)
    _blush(c); _w_mouth(c)

def f02_happy_blush(c: mmCanvas):
    for side in (-1, 1):
        for gx, gy in [(-3, 0), (-2, -1), (-1, -2), (0, -3), (1, -2), (2, -1), (3, 0)]:
            c.pix(gx, gy, 4.2, INK, ox_mm=side * 30.5, oy_mm=6.0)
    _blush(c, double=True); _w_mouth(c)

def f03_excited_squee(c: mmCanvas):
    for gx, gy in [(-2, -2), (-1, -1), (0, 0), (-1, 1), (-2, 2)]:
        c.pix(gx, gy, 4.4, PINK, ox_mm=-29.5, oy_mm=12.0)
    for gx, gy in [(2, -2), (1, -1), (0, 0), (1, 1), (2, 2)]:
        c.pix(gx, gy, 4.4, PINK, ox_mm=29.5, oy_mm=12.0)
    _blush(c)
    c.pie_mm(0.0, -18.0, 28.0, 24.0, start=0, end=180, fill=PINK)

def f04_playful_wink(c: mmCanvas):
    _eye_bar(c, -1)  # Left eye open (cuttable for see-through!)
    for gx, gy in [(2, -2), (1, -1), (0, 0), (1, 1), (2, 2)]:
        c.pix(gx, gy, 4.4, PINK, ox_mm=30.5, oy_mm=11.0)
    _blush(c); _w_mouth(c)

def f05_starry_idol(c: mmCanvas):
    for side in (-1, 1):
        cx, cy = side * 30.5, 11.5
        pts = [
            (cx, cy + 14.5), (cx + 4.2, cy + 4.2), (cx + 14.5, cy),
            (cx + 4.2, cy - 4.2), (cx, cy - 14.5), (cx - 4.2, cy - 4.2),
            (cx - 14.5, cy), (cx - 4.2, cy + 4.2),
        ]
        c.poly_mm(pts, fill=PINK)
        c.oval_mm(cx, cy, 6.2, 6.2, fill=YELLOW)
    _blush(c); _w_mouth(c)

def f06_heart_eyes(c: mmCanvas):
    heart_grid = [
        (-2, -2), (-1, -2), (1, -2), (2, -2),
        (-3, -1), (-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (3, -1),
        (-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (3, 0),
        (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1),
        (-1, 2), (0, 2), (1, 2),
        (0, 3),
    ]
    for side in (-1, 1):
        for gx, gy in heart_grid:
            c.pix(gx, gy, 3.8, RED_HEART, ox_mm=side * 30.5, oy_mm=12.0)
    _blush(c, color=PINK_SOFT, double=True); _w_mouth(c)

def f07_shocked_sweat(c: mmCanvas):
    for side in (-1, 1):
        c.oval_mm(side * 30.5, 11.5, 19.0, 23.0, outline=INK, width_mm=3.2)
    _sweatdrop(c, 52.0, 27.0)
    c.oval_mm(0.0, -24.0, 11.5, 14.0, outline=PINK, width_mm=2.6)

def f08_crying_waterfall(c: mmCanvas):
    for side in (-1, 1):
        ex = side * 30.5
        c.rect_mm(ex, 19.0, 22.0, 4.6, fill=INK)
        c.rect_mm(ex, 8.0, 5.2, 18.0, fill=INK)
        c.rect_mm(ex - 6.8, -10.0, 4.4, 52.0, fill=CYAN)
        c.rect_mm(ex + 6.8, -10.0, 4.4, 52.0, fill=CYAN)
    c.arc_mm(0.0, -28.0, 24.0, 18.0, start=190, end=350, fill=PINK, width_mm=3.0)

def f09_teary_puppy(c: mmCanvas):
    _eye_bar(c, -1); _eye_bar(c, 1)
    # Sparkling cyan tear pools under outer eye corners
    for side in (-1, 1):
        c.oval_mm(side * 37.5, -2.5, 7.5, 7.5, fill=CYAN)
        c.oval_mm(side * 42.5, -9.0, 4.8, 4.8, fill=CYAN)
    _blush(c, color=PINK_SOFT)
    # Quivering little wavy sad mouth
    pts = [(-16, -24), (-10, -21), (-5, -25), (0, -21), (5, -25), (10, -21), (16, -24)]
    c.line_mm(pts, fill=PINK, width_mm=2.8)

def f10_smug_cat(c: mmCanvas):
    for side in (-1, 1):
        ex = side * 30.5
        c.rect_mm(ex, 16.5, 24.0, 4.6, fill=INK)
        c.pie_mm(ex, 17.5, 15.0, 18.0, start=0, end=180, fill=INK)
    _blush(c); _w_mouth(c)

def f11_pouty_grump(c: mmCanvas):
    # Angled cute grumpy eyebrows + dots
    c.line_mm([(-41.0, 22.0), (-20.0, 15.0)], fill=INK, width_mm=3.8)
    c.line_mm([(41.0, 22.0), (20.0, 15.0)], fill=INK, width_mm=3.8)
    for side in (-1, 1):
        c.oval_mm(side * 30.5, 7.0, 11.0, 11.0, fill=INK)
    _blush(c, double=True)
    c.line_mm([(-8.0, -25.0), (0.0, -20.0), (8.0, -25.0)], fill=PINK, width_mm=3.2)

def f12_dizzy_overload(c: mmCanvas):
    # Swirling spiral eyes!
    for side in (-1, 1):
        cx, cy = side * 30.5, 11.5
        pts = []
        for k in range(55):
            th = k * 0.28
            r = 0.24 * k
            pts.append((cx + side * r * math.cos(th), cy + r * math.sin(th)))
        c.line_mm(pts, fill=INK, width_mm=2.4)
    _sweatdrop(c, 52.0, 28.0)
    pts = [(-22, -23), (-14, -18), (-7, -26), (0, -18), (7, -26), (14, -18), (22, -23)]
    c.line_mm(pts, fill=PINK, width_mm=3.0)

def f13_loading_buffering(c: mmCanvas):
    # Pixel loading spinner rings for eyes + progress bar mouth!
    for side in (-1, 1):
        cx, cy = side * 30.5, 12.5
        for k in range(8):
            a = math.radians(k * 45.0)
            col = CYAN if k < 5 else FAINT_GUIDE
            c.oval_mm(cx + 10.5 * math.cos(a), cy + 10.5 * math.sin(a), 4.6, 4.6, fill=col)
    # Progress bar frame + pink fill blocks
    c.rect_mm(0.0, -23.0, 62.0, 11.0, outline=INK, width_mm=2.2, r_mm=2.0)
    for i in range(5):
        c.rect_mm(-22.0 + i * 9.0, -23.0, 6.8, 6.6, fill=PINK)

def f14_sleepy_zzz(c: mmCanvas):
    for side in (-1, 1):
        c.rect_mm(side * 30.5, 10.0, 22.0, 4.8, fill=INK, r_mm=2.0)
    _blush(c, color=PINK_SOFT)
    c.oval_mm(0.0, -23.0, 9.0, 11.0, outline=PINK, width_mm=2.5)
    # Floating pixel Z's upper right
    for zx, zy, sc in [(46.0, 24.0, 4.0), (54.0, 32.0, 5.2)]:
        c.line_mm([(zx - sc, zy + sc), (zx + sc, zy + sc), (zx - sc, zy - sc), (zx + sc, zy - sc)], fill=CYAN, width_mm=2.2)

def f15_deadpan_stare(c: mmCanvas):
    _eye_bar(c, -1); _eye_bar(c, 1)
    c.rect_mm(0.0, -23.0, 32.0, 4.4, fill=INK, r_mm=1.6)

def f16_blank_diy_canvas(c: mmCanvas):
    # Faint alignment crosshairs at adult IPD +-30.5 mm so she can trace/draw her own custom faces!
    for side in (-1, 1):
        c.line_mm([(side * 30.5 - 4.0, 11.0), (side * 30.5 + 4.0, 11.0)], fill=FAINT_GUIDE, width_mm=0.6)
        c.line_mm([(side * 30.5, 7.0), (side * 30.5, 15.0)], fill=FAINT_GUIDE, width_mm=0.6)


EXPRESSIONS: List[Tuple[str, str, bool, Callable[[mmCanvas], None]]] = [
    ("01_Classic_Smile",      "Classic Smile (Cut Eyes for See-Through!)", True,  f01_classic_smile),
    ("02_Happy_Blush",        "Happy Blush (^ w ^)",                       False, f02_happy_blush),
    ("03_Excited_Squee",      "Excited Squee (> w <)",                     False, f03_excited_squee),
    ("04_Playful_Wink",       "Playful Wink (Cut Left Eye for Vision!)",   True,  f04_playful_wink),
    ("05_Starry_Idol",        "Starry Idol Eyes",                          False, f05_starry_idol),
    ("06_Heart_Eyes",         "Heart Eyes",                                False, f06_heart_eyes),
    ("07_Shocked_Sweat",      "Shocked + Sweatdrop (Cut Eyes Optional!)",  True,  f07_shocked_sweat),
    ("08_Crying_Waterfall",   "Crying Waterfall (T _ T)",                  False, f08_crying_waterfall),
    ("09_Teary_Puppy",        "Teary Puppy Eyes (Cut Eyes for Vision!)",   True,  f09_teary_puppy),
    ("10_Smug_Cat",           "Smug Cat Grin",                             False, f10_smug_cat),
    ("11_Pouty_Grump",        "Pouty Grump",                               False, f11_pouty_grump),
    ("12_Dizzy_Overload",     "Dizzy Overload (@ _ @)",                    False, f12_dizzy_overload),
    ("13_Loading_Buffering",  "Rina-chan Board: Loading...",               False, f13_loading_buffering),
    ("14_Sleepy_Zzz",         "Sleepy Mode (zZz)",                         False, f14_sleepy_zzz),
    ("15_Deadpan_Stare",      "Deadpan Stare (Cut Eyes for Vision!)",      True,  f15_deadpan_stare),
    ("16_Blank_DIY_Canvas",   "Blank DIY Template (Draw Your Own!)",       False, f16_blank_diy_canvas),
]


def _load_fonts():
    try:
        return (
            ImageFont.truetype("arialbd.ttf", 44),
            ImageFont.truetype("arial.ttf", 30),
            ImageFont.truetype("arialbd.ttf", 28),
        )
    except Exception:
        f = ImageFont.load_default()
        return f, f, f


def generate_all():
    f_hdr, f_sub, f_card = _load_fonts()

    # Clear old Pi faces & regenerate all 16 crisp 1024x768 LCD PNGs
    for old in PI_FACES_DIR.glob("*.png"):
        old.unlink()

    pdf_pages: List[Image.Image] = []
    cropped_for_docx: List[Tuple[str, str, Path]] = []
    thumbs: List[Tuple[str, Image.Image]] = []

    for idx, (slug, label, see_thru, fn) in enumerate(EXPRESSIONS, 1):
        # 1. 1024x768 Edition 1 8-inch LCD PNG
        lcd_im = Image.new("RGB", (LCD_W, LCD_H), WHITE)
        c_lcd = mmCanvas(lcd_im, LCD_W / 2.0, LCD_H / 2.0 + 18.0, LCD_PX_PER_MM)
        fn(c_lcd)
        lcd_im.save(PI_FACES_DIR / f"{slug}.png")

        # 2. Exact 1:1 Cropped Face Sheet PNG (153 x 131 mm @ 300 DPI = 1807 x 1547 px -> for Editable Word .docx!)
        crop_w = int(round((SHEET_W_MM + 2.0) * PX_PER_MM))
        crop_h = int(round((SHEET_H_MM + 2.0) * PX_PER_MM))
        crop_im = Image.new("RGB", (crop_w, crop_h), WHITE)
        c_crop = mmCanvas(crop_im, crop_w / 2.0, crop_h / 2.0, PX_PER_MM)
        # Draw grey scissors outline (hidden under magnetic silver bezel!)
        pts_px = [c_crop.pt(x, y) for x, y in SHEET_OUTLINE_MM]
        for i in range(len(pts_px)):
            c_crop.d.line([pts_px[i], pts_px[(i + 1) % len(pts_px)]], fill=GREY_GUIDE, width=4)
        fn(c_crop)
        crop_path = PRINT_DIR / f"_crop_{slug}.png"
        crop_im.save(crop_path, dpi=(DPI, DPI))
        cropped_for_docx.append((slug, label, crop_path))
        thumbs.append((f"{idx:02d}. {slug.split('_', 1)[1].replace('_', ' ')}", crop_im.copy()))

        # 3. Full 300 DPI US Letter Page (1 face cleanly centered + 50 mm scale check bar!)
        page = Image.new("RGB", (PAGE_W, PAGE_H), WHITE)
        d = ImageDraw.Draw(page)
        d.text((140, 130), f"RINA-CHAN BOARD — MAGNETIC FACE SHEET {idx:02d} / 16", fill=INK, font=f_hdr)
        d.text((140, 190), "PRINT AT 100% ACTUAL SIZE ON 110 LB WHITE CARDSTOCK (DO NOT SCALE TO FIT)", fill=(95, 102, 116), font=f_sub)

        # 50.0 mm calibration ruler
        rx0, ry = 140, 280
        d.line([rx0, ry, rx0 + 50.0 * PX_PER_MM, ry], fill=INK, width=6)
        d.line([rx0, ry - 18, rx0, ry + 18], fill=INK, width=6)
        d.line([rx0 + 50.0 * PX_PER_MM, ry - 18, rx0 + 50.0 * PX_PER_MM, ry + 18], fill=INK, width=6)
        d.text((rx0 + 53.0 * PX_PER_MM, ry - 18), "50.0 mm SCALE CHECK BAR (Verify with ruler!)", fill=(85, 92, 106), font=f_sub)

        page.paste(crop_im, ((PAGE_W - crop_w) // 2, (PAGE_H - crop_h) // 2 + 20))

        tag = "CUT OUT BLACK EYE BARS WITH CRAFT KNIFE TO SEE THROUGH MESH" if see_thru else "LEAVE UNCUT — FLIP MASK UP ON HEADPHONE HINGE TO WALK AROUND"
        d.text((140, PAGE_H - 360), f"EXPRESSION:  {label}", fill=INK, font=f_hdr)
        d.text((140, PAGE_H - 295), f"VISION TIP:  {tag}", fill=PINK if see_thru else (90, 98, 114), font=f_sub)
        d.text((140, PAGE_H - 235), "SWAP IN 1 SECOND: Pop off magnetic silver frame, drop paper onto Rear Frame ledge, snap frame back on!", fill=(85, 92, 106), font=f_sub)
        pdf_pages.append(page)

    # Save 16-page 300 DPI US Letter PDF
    pdf_path = PRINT_DIR / "Rina_16_Faces_Printable_USLetter_100pct.pdf"
    pdf_pages[0].save(pdf_path, "PDF", resolution=DPI, save_all=True, append_images=pdf_pages[1:])

    # Save Editable Word `.docx` with all 16 faces at exact 1:1 physical scale (6.10" wide = 155 mm!)
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    for sec in doc.sections:
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11.0)
        sec.top_margin = Inches(0.6)
        sec.bottom_margin = Inches(0.6)
        sec.left_margin = Inches(0.75)
        sec.right_margin = Inches(0.75)

    p0 = doc.add_paragraph()
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r0 = p0.add_run("Rina-chan Board — 16 Printable & Editable Character Faces")
    r0.bold = True; r0.font.size = Pt(20); r0.font.color.rgb = RGBColor(26, 28, 34)

    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p1.add_run(
        "Print any page at 100% Actual Size on thick 110 lb white cardstock! "
        "Each face is already sized to exact real-world dimensions (6.10 in × 5.24 in / 155 × 133 mm) "
        "so it drops straight into the Low-Tech Magnetic Rina-chan Board frame. Cut along the light grey outline "
        "(the silver magnetic frame hides the cut edge completely!)."
    )
    r1.font.size = Pt(10.5)

    for idx, (slug, label, crop_path) in enumerate(cropped_for_docx, 1):
        if idx > 1:
            doc.add_page_break()
        ph = doc.add_paragraph()
        ph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rh = ph.add_run(f"Face {idx:02d} of 16 — {label}")
        rh.bold = True; rh.font.size = Pt(14); rh.font.color.rgb = RGBColor(242, 72, 152)

        pi = doc.add_paragraph()
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.add_run().add_picture(str(crop_path), width=Inches((SHEET_W_MM + 2.0) / 25.4))

        pf = doc.add_paragraph()
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rf = pf.add_run("Cut on the outer grey line • Print at 100% scale • @CosplayDad3D (cosplaydad3d.web.app)")
        rf.font.size = Pt(9.5); rf.font.color.rgb = RGBColor(100, 108, 120)

    docx_path = PRINT_DIR / "Rina_16_Faces_Editable_Templates.docx"
    doc.save(str(docx_path))

    # Build 2400x1800 (4:3) 4x4 Showcase Contact Sheet for MakerWorld Gallery, Build Guide & Web App!
    grid = Image.new("RGB", (2400, 1800), (18, 21, 28))
    dg = ImageDraw.Draw(grid)
    try:
        fg_t = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 62)
        fg_s = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 34)
        fg_l = ImageFont.truetype("arialbd.ttf", 24)
    except Exception:
        fg_t = fg_s = fg_l = f_hdr

    dg.text((90, 48), "16 INCLUDED CHARACTER FACES — PRINTABLE PDF, WORD & LCD PACK", fill=(250, 252, 255), font=fg_t)
    dg.text((90, 130), "Exact 1:1 US Letter Cardstock Sheets + Editable .DOCX + 1024x768 Pi LCD PNGs • Swap in 1 Second!", fill=(34, 211, 238), font=fg_s)

    cell_w, cell_h = 540, 365
    start_x, start_y = 90, 210
    gap_x, gap_y = 20, 22
    for idx, (title_txt, im_t) in enumerate(thumbs):
        row, col = divmod(idx, 4)
        x0 = start_x + col * (cell_w + gap_x)
        y0 = start_y + row * (cell_h + gap_y)
        dg.rounded_rectangle([x0, y0, x0 + cell_w, y0 + cell_h], radius=16, fill=(255, 255, 255), outline=(55, 65, 82), width=3)
        # Fit cropped face cleanly inside top 305 px of tile
        tw = int(cell_w * 0.72)
        th = int(tw * im_t.height / im_t.width)
        if th > 290:
            th = 290
            tw = int(th * im_t.width / im_t.height)
        rs = im_t.resize((tw, th), Image.Resampling.LANCZOS)
        grid.paste(rs, (x0 + (cell_w - tw) // 2, y0 + 12 + (295 - th) // 2))
        dg.rounded_rectangle([x0 + 12, y0 + cell_h - 46, x0 + cell_w - 12, y0 + cell_h - 8], radius=8, fill=(26, 30, 40))
        dg.text((x0 + 24, y0 + cell_h - 40), title_txt, fill=(242, 245, 252), font=fg_l)

    grid_path = PRINT_DIR / "Rina_16_Faces_Showcase_Grid_2400x1800.jpg"
    grid.save(grid_path, quality=94)

    # Clean temp _crop PNGs
    for _, _, cp in cropped_for_docx:
        cp.unlink(missing_ok=True)

    print("16 FACES PACK COMPLETE:")
    print("  PDF :", pdf_path)
    print("  DOCX:", docx_path)
    print("  GRID:", grid_path)
    print("  LCD :", PI_FACES_DIR, f"({len(list(PI_FACES_DIR.glob('*.png')))} PNGs)")


if __name__ == "__main__":
    generate_all()
