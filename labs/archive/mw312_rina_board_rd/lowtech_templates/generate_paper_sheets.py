"""
Low-Tech Magnetic Quick-Swap Rina-chan Board — 300 DPI Ready-to-Print Paper/Cardstock Sheets
============================================================================================
Generates exact 1:1 millimeter US Letter (8.5 x 11 in) printable PDF & PNG sheets!
Just print at "100% / Actual Size" on 110 lb (200-300 gsm) white cardstock, cut along the
outer dashed silhouette outline (153 x 131 mm -> fits dead-flush inside the Low-Tech Rear
Carrier's recessed 1.35 mm locator pocket!), optionally cut out the dashed eye slits with a
hobby knife to see through the black eye mesh, and SNAP the magnetic silver bezel on!
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent / "printable_sheets"
OUT_DIR.mkdir(parents=True, exist_ok=True)

DPI = 300
PX_PER_MM = DPI / 25.4  # 11.8110236 px/mm
PAGE_W = int(round(8.5 * DPI))   # 2550 px
PAGE_H = int(round(11.0 * DPI))  # 3300 px

# Exact 1:1 Paper Sheet Cut Outline (matches Low-Tech Rear Carrier recessed pocket with -0.6 mm drop-in clearance!)
# Inner visible aperture is 146 x 124 mm; paper sits +3.5 mm wider all around under the magnetic silver bezel!
SHEET_OUTLINE_MM = [
    (0.0, 44.5),     # Center eyebrow V-dip
    (38.0, 65.5),    # Right eyebrow peak
    (76.5, 43.5),    # Right upper shoulder
    (70.0, -44.0),   # Right lower cheek
    (49.5, -65.5),   # Right bottom chamfer
    (-49.5, -65.5),  # Left bottom chamfer
    (-70.0, -44.0),  # Left lower cheek
    (-76.5, 43.5),   # Left upper shoulder
    (-38.0, 65.5),   # Left eyebrow peak
]

WHITE = (255, 255, 255)
INK = (26, 28, 34)
PINK = (242, 74, 152)
PINK_SOFT = (255, 150, 200)
CYAN = (56, 186, 250)
CUT_GREY = (155, 162, 174)


def _mm_to_px(x_mm: float, y_mm: float, cx: float, cy: float) -> tuple[float, float]:
    return (cx + x_mm * PX_PER_MM, cy - y_mm * PX_PER_MM)


def _draw_cut_outline(d: ImageDraw.ImageDraw, cx: float, cy: float, label: str, font):
    pts = [_mm_to_px(x, y, cx, cy) for x, y in SHEET_OUTLINE_MM]
    # Crisp light-grey scissors cut-line (hidden completely under the magnetic silver bezel!)
    for i in range(len(pts)):
        p1, p2 = pts[i], pts[(i + 1) % len(pts)]
        d.line([p1, p2], fill=CUT_GREY, width=4)
    # Small label well below bottom chin cut line (zero overlap!)
    d.text((cx - 560, cy + 74 * PX_PER_MM), f"CUT ON OUTER GREY LINE  |  {label}", fill=(85, 92, 105), font=font)


def _pix_mm(d: ImageDraw.ImageDraw, cx: float, cy: float, gx: int, gy: int, size_mm: float, color, ox_mm=0.0, oy_mm=0.0):
    x0, y0 = _mm_to_px(ox_mm + gx * size_mm, oy_mm - gy * size_mm, cx, cy)
    s = size_mm * PX_PER_MM
    d.rectangle([x0 - s / 2, y0 - s / 2, x0 + s / 2 - 2, y0 + s / 2 - 2], fill=color)


def _draw_blush_and_w(d, cx, cy, soft=False):
    c = PINK_SOFT if soft else PINK
    for side in (-1, 1):
        for dx in (-1, 0, 1):
            _pix_mm(d, cx, cy, side * 10 + dx, 0, 4.4, c, oy_mm=-11.0)
    w_pts = [(-6, 0), (-5, 1), (-4, 2), (-3, 3), (-2, 2), (-1, 1), (0, 0), (1, 1), (2, 2), (3, 3), (4, 2), (5, 1), (6, 0)]
    for gx, gy in w_pts:
        _pix_mm(d, cx, cy, gx, gy, 4.4, PINK, oy_mm=-18.0)


def _draw_face(d, cx, cy, kind: str, font):
    _draw_cut_outline(d, cx, cy, kind, font)
    if kind == "01_CLASSIC (Cut Eyes For See-Through)":
        for side in (-1, 1):
            x0, y0 = _mm_to_px(side * 30.5 - 6.5, 24.0, cx, cy)
            x1, y1 = _mm_to_px(side * 30.5 + 6.5, -2.0, cx, cy)
            d.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=INK)
        _draw_blush_and_w(d, cx, cy)
    elif kind == "02_HAPPY_BLUSH":
        for side in (-1, 1):
            for gx, gy in [(-3, 0), (-2, -1), (-1, -2), (0, -3), (1, -2), (2, -1), (3, 0)]:
                _pix_mm(d, cx, cy, gx, gy, 4.4, INK, ox_mm=side * 29.0, oy_mm=6.0)
        _draw_blush_and_w(d, cx, cy)
    elif kind == "03_EXCITED_GTLT":
        for gx, gy in [(-2, -2), (-1, -1), (0, 0), (-1, 1), (-2, 2)]:
            _pix_mm(d, cx, cy, gx, gy, 4.4, PINK, ox_mm=-28.0, oy_mm=12.0)
        for gx, gy in [(2, -2), (1, -1), (0, 0), (1, 1), (2, 2)]:
            _pix_mm(d, cx, cy, gx, gy, 4.4, PINK, ox_mm=28.0, oy_mm=12.0)
        _draw_blush_and_w(d, cx, cy)
    elif kind == "04_SHOCKED (Cut Eyes For See-Through)":
        for side in (-1, 1):
            x0, y0 = _mm_to_px(side * 30.5 - 9.5, 24.0, cx, cy)
            x1, y1 = _mm_to_px(side * 30.5 + 9.5, 0.0, cx, cy)
            d.ellipse([x0, y0, x1, y1], outline=INK, width=28)
        # Cyan sweatdrop
        tx, ty = _mm_to_px(50.0, 30.0, cx, cy)
        d.polygon([(tx, ty - 65), (tx + 50, ty + 35), (tx - 50, ty + 35)], fill=CYAN)
        d.ellipse([tx - 50, ty - 5, tx + 50, ty + 85], fill=CYAN)
        mx0, my0 = _mm_to_px(-6.0, -16.0, cx, cy)
        mx1, my1 = _mm_to_px(6.0, -30.0, cx, cy)
        d.ellipse([mx0, my0, mx1, my1], outline=PINK, width=22)
    elif kind == "05_CRYING":
        for side in (-1, 1):
            ex, ey = _mm_to_px(side * 28.0, 20.0, cx, cy)
            d.rectangle([ex - 110, ey - 22, ex + 110, ey + 22], fill=INK)
            d.rectangle([ex - 26, ey + 22, ex + 26, ey + 175], fill=INK)
            d.rectangle([ex - 80, ey + 25, ex - 38, ey + 420], fill=CYAN)
            d.rectangle([ex + 38, ey + 25, ex + 80, ey + 420], fill=CYAN)
        mx0, my0 = _mm_to_px(-14.0, -18.0, cx, cy)
        mx1, my1 = _mm_to_px(14.0, -38.0, cx, cy)
        d.arc([mx0, my0, mx1, my1], start=190, end=350, fill=PINK, width=24)
    elif kind == "06_BLANK_DIY_TEMPLATE (Draw Your Own!)":
        # Tiny faint eye-alignment crosshairs so she can draw custom faces easily
        for side in (-1, 1):
            ex, ey = _mm_to_px(side * 28.0, 11.0, cx, cy)
            d.line([ex - 18, ey, ex + 18, ey], fill=(220, 224, 232), width=3)
            d.line([ex, ey - 18, ex, ey + 18], fill=(220, 224, 232), width=3)


def generate_all():
    try:
        f_hdr = ImageFont.truetype("arialbd.ttf", 44)
        f_sub = ImageFont.truetype("arial.ttf", 30)
    except Exception:
        f_hdr = f_sub = ImageFont.load_default()

    faces = [
        "01_CLASSIC (Cut Eyes For See-Through)",
        "02_HAPPY_BLUSH",
        "03_EXCITED_GTLT",
        "04_SHOCKED (Cut Eyes For See-Through)",
        "05_CRYING",
        "06_BLANK_DIY_TEMPLATE (Draw Your Own!)",
    ]
    pages = []
    # Clean 1-face-per-page layout (131 mm tall centered on 279 mm US Letter -> huge safe printer margins, zero overlap!)
    for p_idx, face_name in enumerate(faces, 1):
        im = Image.new("RGB", (PAGE_W, PAGE_H), WHITE)
        d = ImageDraw.Draw(im)
        d.text((150, 140), f"RINA-CHAN BOARD LOW-TECH MAGNETIC SHEET — {p_idx}/6", fill=INK, font=f_hdr)
        d.text((150, 200), "PRINT AT 100% ACTUAL SIZE ON 110 LB WHITE CARDSTOCK (DO NOT SCALE TO FIT)", fill=(95, 102, 115), font=f_sub)
        # 50 mm scale calibration ruler bar
        r_x0, r_y = 150, 290
        d.line([r_x0, r_y, r_x0 + 50.0 * PX_PER_MM, r_y], fill=INK, width=6)
        d.line([r_x0, r_y - 18, r_x0, r_y + 18], fill=INK, width=6)
        d.line([r_x0 + 50.0 * PX_PER_MM, r_y - 18, r_x0 + 50.0 * PX_PER_MM, r_y + 18], fill=INK, width=6)
        d.text((r_x0 + 53.0 * PX_PER_MM, r_y - 18), "50.0 mm SCALE CHECK BAR (Verify with ruler!)", fill=(85, 92, 105), font=f_sub)

        _draw_face(d, PAGE_W / 2.0, PAGE_H / 2.0 + 40.0, face_name, f_sub)

        d.text((150, PAGE_H - 220), "HOW TO SWAP: Pop off the magnetic silver bezel, drop sheet into the Rear Carrier ledge, snap bezel back on!", fill=(85, 92, 105), font=f_sub)
        png_path = OUT_DIR / f"Rina_LowTech_Face_{p_idx:02d}_300DPI.png"
        im.save(png_path, dpi=(DPI, DPI))
        pages.append(im)

    # Remove stale 2-up PNGs if present
    for old in OUT_DIR.glob("Rina_LowTech_Faces_Page*_300DPI.png"):
        old.unlink()

    pdf_path = OUT_DIR / "Rina_LowTech_Magnetic_Face_Sheets_USLetter_100pct.pdf"
    pages[0].save(pdf_path, "PDF", resolution=DPI, save_all=True, append_images=pages[1:])
    print(f"Generated 6-page 300 DPI printable PDF & 6 PNGs in {OUT_DIR}")


if __name__ == "__main__":
    generate_all()
